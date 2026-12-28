/* fl26join.dll -- see which of our competitions reach the season door, and what it says.
 *
 * Every competition that enters a Master League season goes through one function,
 * 0x1413ac170(ctx, id) -- the door. Measured 2026-09-22 with the observer below: 65 entries
 * in a season, every one of them from the call inside it. The door has two feeders:
 *
 *   the season builder 0x1413156e0(ctx, events, include): walks every regulation and calls
 *   the door for each id that is in `include` (a u16 vector assembled from a static table in
 *   the exe, keyed by the day's event codes) and has +0x304 bit 8 set;
 *
 *   register_all 0x141343bf0(ctx, vec): calls the door for every id in `vec` plus every
 *   regulation whose parent (+0x76) is in it. Its callers are the promotion/relegation
 *   apply (0x141367010) and a few per-competition dispatch cases.
 *
 * Inside the door the only refusals are "no such record" and "+0x304 bit 8 clear"; the kind
 * switch after them admits kinds 2/5/6 outright and routes kind 1 (a league) through
 * 0x1413f36c0 -> 0x1413f3e00, which returns 1 on every path but a failed lookup. And the
 * flag is not the difference either: sampled live (tools/flagwatch.py, 2026-09-22), it is
 * clear on every regulation at the title screen and switches on for all of them at once,
 * ours included, a minute before the first season is built. So either our ids never reach
 * the door, or the door says yes and something after it throws the result away. This
 * module exists to see which, with nothing inferred:
 *
 *   hook 1 (register_all): appends our ids to the vector it is given, so the second feeder
 *          offers them too, and logs the vector the game assembled;
 *   hook 2 (enter_season 0x14158f420): logs every id that actually enters, with the return
 *          address that asked for it;
 *   hook 3 (builder): logs the include list the builder was handed, per build;
 *   hook 4 (door): logs, for our ids and a few shipped controls, the answer the door gave
 *          and the flag/kind/club fields of the record at that moment.
 *
 * Everything is also appended to a text file (path given by the loader) as it happens,
 * because the run that would have answered this on 2026-09-22 died in the protector's
 * intermittent 0x1484ed4c0 crash before the in-memory log was drained into sider.log.
 *
 * Built with `zig cc` (tools/native/build-join.sh). Our own code, no third-party binaries.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>

#define JOIN_RVA 0x1343bf0   /* register_all(ctx, vec_u16* comps) -- the real season list */
#define REG_RVA  0x158f420   /* enter_season(u16 compid, u8 create, u8 flag) -> bool       */
#define BLD_RVA  0x13156e0   /* season builder(ctx, events, vec_u16* include)               */
#define DOOR_RVA 0x13ac170   /* door(ctx, u16 id) -> bool: the one way into a season        */
#define SET_RVA  0x14ca020   /* setRunsThisSeason(rec, bool): +0x304 bit 8                  */
#define CLOSE_RVA 0x1363210  /* close_listed(ctx, vec_u16*): New Year close of calendar-year comps */
#define BLD_RET_RVA 0x1315c0b /* return address of the builder's call to the door (0x141315c06)  */
#define OWNER_RVA 0x3705e10  /* *(void**)  -> owner; [owner+0x48] = edit block              */
#ifndef REG_ARRAY_OFF   /* fallback only: reg_off() reads the real one from the code */
#define REG_ARRAY_OFF 0x1d4c330 /* edit block + this = regulation records, stride 0x314 (caps sets) */
#endif
#define REG_STRIDE    0x314
#define REG_CAP       lay_regcap() /* the caps set's rows: 600 (0.3.0), 1200 (limits set); unused rows carry id 0 */

#define MAX_IDS   1024       /* our competitions (64 until the limits branch: a world of 75+ leagues;
                                256 until the league band 320..499, ~250 leagues and their cups) */
#define MAX_LIST  8192       /* merged include list: the shipped one and every id of ours (join_pre
                                refuses a list longer than MAX_LIST - MAX_IDS). 2048 until the
                                limits branch: fl26swiss's teardown list (TD_MAX 4096, ~256 cups
                                of ours and their rows) comes in here before ours are added */
/* Per-id memory (g_moved_conf, g_door_yes, g_cal_shut) is indexed by the regulation id itself:
   every base id, 1..1023 (a regulation id is stage << 10 | base id). Until the league band it was
   256, and an id of 256 or more silently skipped the bookkeeping -- for a January-December league
   of ours that is the doubled schedule and the missing second season the comments below describe. */
#define ID_SLOTS  1024

/* 15 whole instructions worth of prologue at each site, checked before anything is written */
static const unsigned char SIG_JOIN[16] = {
  0x41,0x56, 0x48,0x83,0xec,0x40, 0x48,0x89,0x5c,0x24,0x50, 0x48,0x89,0x6c,0x24,0x68 };
static const unsigned char SIG_REG[15] = {    /* mov [rsp+18],r8b; mov [rsp+10],dl; mov [rsp+8],cx; push rbx */
  0x44,0x88,0x44,0x24,0x18, 0x88,0x54,0x24,0x10, 0x66,0x89,0x4c,0x24,0x08, 0x53 };
static const unsigned char SIG_BLD[15] = {    /* mov [rsp+18],r8; mov [rsp+10],rdx; push rbp; push rsi; push rdi; push r12 */
  0x4c,0x89,0x44,0x24,0x18, 0x48,0x89,0x54,0x24,0x10, 0x55, 0x56, 0x57, 0x41,0x54 };
static const unsigned char SIG_DOOR[14] = {   /* mov rax,rsp; push rsi; push rdi; push r14; sub rsp,0xa0 */
  0x48,0x8b,0xc4, 0x56, 0x57, 0x41,0x56, 0x48,0x81,0xec,0xa0,0x00,0x00,0x00 };

/* and dword [rcx+0x304], 0xfffffeff; movzx eax, dl; and eax, 1 -- 16 bytes, no rip-relative */
static const unsigned char SIG_SET[16] = {
  0x81,0xa1,0x04,0x03,0x00,0x00,0xff,0xfe,0xff,0xff, 0x0f,0xb6,0xc2, 0x83,0xe0,0x01 };

/* mov [rsp+8],rbx; mov [rsp+10],rsi; push rdi; sub rsp,0x20 */
static const unsigned char SIG_CLOSE[15] = {
  0x48,0x89,0x5c,0x24,0x08, 0x48,0x89,0x74,0x24,0x10, 0x57, 0x48,0x83,0xec,0x20 };

typedef struct { uint16_t* b; uint16_t* e; uint16_t* c; } vec16_t;

static uint64_t           g_base = 0;
#include "fl26layout.h"   /* block offsets read from the code fl26caps patched */
unsigned char*            g_tramp_join = 0;   /* referenced by the naked stubs */
unsigned char*            g_tramp_reg  = 0;
unsigned char*            g_tramp_bld  = 0;
unsigned char*            g_tramp_door = 0;
unsigned char*            g_tramp_set  = 0;
unsigned char*            g_tramp_close = 0;
static char               g_path[520];      /* text file the log is mirrored to, "" = none */
static volatile uint32_t* g_cave = 0;

static uint16_t  g_ids[MAX_IDS];
static int       g_nids = 0;
static uint16_t  g_list[MAX_LIST];
static vec16_t   g_vec;

/* Extra competitions that must be present in the calendar-year season builder.
   Keep these separate from g_ids: g_ids are leagues appended to register_all and
   participate in the league-specific rollover/door logic below. */
static uint16_t  g_builder_extra[MAX_IDS];
static int       g_nbuilder_extra = 0;
/* B318 (huliaanos 04.11., the Suomen Cup): a cup of a January-December country of ours is on
 * the New Year list, but the builder offers it before our leagues are in -- they join through
 * register_all -- so the door, which draws the cup's clubs from its leagues, says no, and the
 * cup has no season (no header entry, 2025 nor 2026). It goes in behind them instead: set when
 * the door lets a builder extra in, cleared by the next calendar-year build. */
static uint8_t   g_extra_yes[MAX_IDS];
/* B333 (huliaanos 05.11. and Uncle Lanscilo 06.11.: the Suomen Cup, NM Cupen, Svenska Cupen; the
 * Megapack's Logmanssteypid on 25.06.2027): past B318 the door lets that cup into the season, and
 * nothing ever gives it clubs. A cup of an August-May country gets them in the game's July season
 * pass (fl26chain: "cup N: ... (season pass)"); a region of ours with January-December leagues has
 * no such pass, so the cup's list stayed empty -- "The lineup of teams eligible for this
 * competition has not been decided", not one match all year, and its Fixtures screen took the
 * game down. So when the door lets such a cup in, it is handed the clubs of its league here,
 * through the game's setter; fl26chain, hooked on the same setter, makes that the field the
 * world asks for (cupall: both leagues in turn; cupn: the cap). Once per build. */
static uint16_t  g_calcup_top[MAX_IDS];    /* per builder extra: the league it takes clubs from, 0 = none */
static uint8_t   g_calcup_given[MAX_IDS];
static void cal_cup_give(int i);
static uint16_t  g_builder_list[MAX_LIST];
static vec16_t   g_builder_vec;
typedef struct { uint16_t id, conf; } builder_conf_t;
static builder_conf_t g_builder_conf[MAX_IDS];
static int g_nbuilder_conf = 0;

/* B234 (mohamed 25.10., and every Modpack): the super cups of our August-May leagues played the
 * first season only. A new career enters them with the shipped super cups (dated as 128); the
 * July build that starts every later season enters only what its compiled include list names
 * -- the shipped super cups 86-92, 95, 128-130 are on it, ours (263, 267, 270, 276, 278, 284 in
 * the Modpack) never were. Measured on the Modpack's third season (0.2.4, sider log of day 180
 * to day 274): every national cup of ours entered, not one super cup. So they go on the July
 * builder's list, as the calendar-year cups go on the New Year one, with UEFA's runtime
 * confederation for the length of the build when they carry another (the July build takes only
 * UEFA's, see MOVED): pairs { id, its own runtime conf }. */
static uint16_t g_july_extra[MAX_IDS];
static uint8_t  g_july_was[MAX_IDS];   /* 0x80 | its own conf while it carries UEFA's */
static int      g_njuly = 0;

static int builder_runtime_conf(uint16_t id)
{
  for (int i = 0; i < g_nbuilder_conf; i++)
    if (g_builder_conf[i].id == id) return g_builder_conf[i].conf;
  return -1;
}

/* 0 register_all calls, 1 ids appended, 2 register_all calls refused because the list was
   already long, 3 registrations observed, 4 builder calls, 5 door calls, 6 door refusals,
   7 door calls for our ids */
static volatile uint32_t g_stat[8];
/* Set by the season builder's include list, read by the door (see door_pre). */
static volatile int g_euro_build = 0;
/* the builder's include list was empty: League mode (or Cup mode) building the one competition
   the player picked and its own pyramid -- there is no register_all after it (see door_rule) */
static volatile int g_solo_build = 0;

/* What the door does with a competition the builder asks about at creation (door_pre), the part
   that touches no game memory.
     DOOR_GAME            the game's own answer
     DOOR_CALYR           refused: a January-December league of ours joins on day 41
     DOOR_LATER           refused: ours, it enters through register_all instead
   B530 (25.11.2026, foxsen_n, FL27 + GigaPack 1.0): League mode with the Austrian Bundesliga.
   The builder came with an empty include list, asked the door about 232, 864, 351, 352, 946-948,
   and we refused all six ("enters via register_all instead") -- but League mode has no
   register_all after its build: "season end: 6 leagues ... (no table)", "flag off(232) clubs 0",
   the game offered the next season at once and then a black screen. A Master League's creation
   builder always lists the game's own leagues (70 ids on GigaPack, never 0), so an empty list is
   the one-competition build of League/Cup mode, and there the door keeps the game's answer. */
enum { DOOR_GAME = 0, DOOR_CALYR = 1, DOOR_LATER = 2 };
static int door_rule(int ours, int at_builder, int calyr, int euro_build, int solo_build)
{
  if (!ours || !at_builder || solo_build) return DOOR_GAME;
  if (calyr) return DOOR_CALYR;
  if (euro_build) return DOOR_GAME;
  return DOOR_LATER;
}
static volatile int g_cal_build = 0;   /* 01/12/2026: the build running now is the calendar-year (New Year / creation) one */
static int rg_active(void);   /* a regional pyramid in the world (fl26_join_regional) */

/* ---- small text log, drained by the Lua loader into sider.log ---- */
static char g_log[65536]; static volatile int g_log_len = 0;
static void logf(const char* fmt, ...)
{
  char line[512]; va_list ap; va_start(ap, fmt);
  int n = vsnprintf(line, sizeof line, fmt, ap); va_end(ap);
  if (n <= 0) return; if (n >= (int)sizeof line) n = sizeof line - 1;
  if (g_path[0]) {
    /* Written line by line, opened and closed each time: slow, and that is the point --
       a crash one instruction later must not take the line with it. */
    FILE* f = fopen(g_path, "ab");
    if (f) { fwrite(line, 1, (size_t)n, f); fputc('\n', f); fclose(f); }
  }
  if (g_log_len + n + 1 >= (int)sizeof g_log) return;
  memcpy(g_log + g_log_len, line, n); g_log_len += n; g_log[g_log_len++] = '\n';
}

static int ours(uint16_t id) { for (int i = 0; i < g_nids; i++) if (g_ids[i] == id) return 1; return 0; }
/* Split-season group phases: never registered by us (the split fills them), but they have a
   season like any league and must be closed on the July list with the rest -- see teardown_pre. */
#define MAX_TD_EXTRA 32
static uint16_t g_td_extra[MAX_TD_EXTRA];
static int      g_ntd_extra = 0;
static int td_extra(uint16_t id) { for (int i = 0; i < g_ntd_extra; i++) if (g_td_extra[i] == id) return 1; return 0; }
/* Ours in a January-December country (the regions whose season type is the calendar year:
   a second division below Colombia's or Japan's). They join on day 41 like the rest, but their
   season ends at New Year with the league above them, not in July: the July teardown closed
   them half way through and they ended every season with no final table (GitHub #27). */
static uint16_t g_cal[MAX_IDS]; static int g_ncal = 0;
static uint32_t listed_n(const unsigned char* rec);
static int july_relist(uint16_t id);
static int calyr(uint16_t id) { for (int i = 0; i < g_ncal; i++) if (g_cal[i] == id) return 1; return 0; }
/* A record's region. With fl26reg128 live the full region (0..127; 0..255 with fl26caps'
   regions step, FL 2027) is the byte at +0x2fe, marked by REG128_MARK at +0x2ff, and the 6-bit
   field at +0x30c bits 7..12 holds min(region, 63); without it the 6-bit field is all there is.
   An unmarked record (an old career before fl26_join_regions repaired it) falls back to the
   6-bit field. */
#define REG128_MARK 0x5a
static int reg128_live(void);
static int rec_region(const unsigned char* rec)
{
  if (!rec) return -1;
  int six = (int)((*(const uint32_t*)(rec + 0x30c) >> 7) & 63);
  if (reg128_live() && rec[0x2ff] == REG128_MARK) return rec[0x2fe];
  return six;
}
/* shipped leagues that do enter, as a yardstick beside ours in the door log */
static int control(uint16_t id) { return id == 17 || id == 21 || id == 50 || id == 81 || id == 82; }

static void list_ids(const uint16_t* b, int n, char* buf, int cap)
{
  int p = 0; buf[0] = 0;
  for (int j = 0; j < n && p < cap - 8; j++) p += snprintf(buf + p, (size_t)(cap - p), "%u ", b[j]);
}

/* ---- the one thing this module changes ----
 *
 * Measured on 2026-09-22 with all four hooks live. Competitions enter a season on two
 * occasions. At creation the season builder 0x1413156e0 admits the calendar-year
 * competitions (a fixed include list of 55 ids; 40 entered, among them our 49, 60 and 162,
 * which reuse shipped calendar-year ids). The rest enter later, in play, when the calendar
 * reaches a registration date: 0x141343bf0 is then called with the ids due that day (on day
 * 41 it was one id, 9) and registers each of them plus every regulation whose parent field
 * (+0x76) names one. The door 0x1413ac170 said YES to every one of ours it was shown, so
 * the only reason 33 of our leagues never had a season was that nothing ever showed them
 * to it -- the id vector comes from a case table over ids 2..175 that cannot be extended.
 *
 * This hook sits on that consumer and hands it a longer vector -- the game's own ids first,
 * unchanged and in order, then ours. Result on 22.09.: all 39 leagues in the world entered
 * on day 41 and 36 of them had a full 38-round schedule; 49, 60 and 162 had a DOUBLE one,
 * because the builder had already let them in at creation and the door does not mind
 * registering a competition twice. So an id whose record already carries a season year
 * (+0x304 bit 8 set) is left out. The caller's vector is not touched, so whoever allocated
 * it still frees exactly what it allocated.
 */
static const unsigned char* find_record(uint16_t cid);
static void log_tables(void);
static void watch_log(const char* when, const vec16_t* in, int always);
static int has_table(uint16_t id);
/* ---- the game's February-December countries moved to August-May (B238) ----
 *
 * Their competitions as the shipped New Year list holds them (logged 2026-10-25 with caps set
 * beta024b9), with their region: Brazil 16, Chile 18, China 21, Japan 24, Saudi Arabia 28 --
 * the countries game_seasons can move (GAME_SEASONS). A moved one (`season 28 0`) had no season
 * at all: the Saudi league, King's Cup and Super Cup were gone from a new career (mohamed
 * 25.10.). The New Year build skips it, its region no longer being a calendar-year one, and
 * the July build never had it: that build takes only competitions whose runtime confederation
 * (+0x300 bits 25-28) is UEFA's, as measured on 2026-10-25 -- 162 on the July teardown and on
 * the builder's list, with AFC's code, was never shown to the door; with UEFA's code for the
 * length of the build it went in like a European league (306 matches, 21 August to 22 May).
 * So a moved competition goes the way of ours -- onto the July list, off every other -- is
 * put on the July builder's list, and carries UEFA's code from that build until the door has
 * answered for it, then its own again (the continental cups read it). */
#define MOVED_N 14
static const uint16_t MOVED[MOVED_N][2] = {
  {29,16}, {163,16}, {31,16}, {67,18}, {68,18}, {120,21}, {127,21}, {132,21},
  {52,24}, {55,24}, {97,24}, {162,28}, {164,28}, {165,28} };
static uint8_t g_moved_conf[ID_SLOTS];   /* 0x80 | its own runtime confederation while it carries UEFA's */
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
/* Ids of ours the door said YES to since the last July teardown: the builder lets 49 and 60
   in at creation, and their table is only made later, so "flagged but no table" alone would
   admit them a second time (2026-09-28: 264 matches for a 12-club double round). */
static uint8_t g_door_yes[ID_SLOTS];
/* Set by the July list, cleared when a calendar-year league of ours closes with its region at
   New Year: in between, such a league is half-way through its season. The July register_all saw
   it flagged with no table (a table is only final at the end) and let it in a second time --
   door YES on day 41 and again after July, a doubled schedule whose extra matches are never
   played, so at New Year it could not be finalised and nobody went up or down (Saudi second
   division under 162, 2026-09-29: "season end: ... 11(no table) 162(below has none)"). The
   door's own memory does not survive a load, this does not need to. */
/* B488 (16.11.2026, a GigaPack career on FL 2027 saved on the hub before 1 August and loaded):
   it did need to. A career built on day 181 has had its July list, so in the run that built it
   this is 1 until New Year, and on 1 August no January-December league of ours goes in -- they
   start after New Year. Loaded, it was 0: all 81 of them went in on 1 August, a whole extra
   season each (~16,000 matches), the match table ran into its twins and the calendar showed no
   league matches. So it starts unknown (-1), goes back to unknown with the rest of a career's
   memory (timeline_check), and while unknown join_pre takes it from the game date instead:
   from July to December, the half the July list opens and the New Year list closes. */
static int g_cal_midseason = -1;
/* Closed this season (reset by the July list): the New Year list closes every calendar-year
   league of ours that no region list has closed yet, and none is closed twice. */
static uint8_t g_cal_shut[ID_SLOTS];
/* The three above belong to one career, not to the run of the game: see timeline_check. */
static void timeline_check(const char* where, int newyear);
/* A season in progress has its rounds: the phase count at +0x300 bits 19-24 and the first
   fixture index at +0x88. A calendar-year league of ours closed at New Year has neither, but it
   does have what the other test goes by: apply (0x141522b50) flags it again the moment it
   resolves the promotion pair, and the table it just finalised stays. So on day 41 it read as
   "already in a season" and was never let back in -- the Saudi second division under 162
   played no second season, and the next New Year promoted last year's top three over again,
   into 162 a second time (2026-09-29: 162 with 286312/286324/286332 twice, 15 distinct clubs;
   live at y3 day 23: 11 flagged, count 16, 0 phases). */
static int has_rounds(const unsigned char* rec)
{
  return rec && ((*(const uint32_t*)(rec + 0x300) >> 19) & 0x3f)
         && *(const uint32_t*)(rec + 0x88) != 0xffffffffu;
}
/* ... but a calendar-year league of ours in a region with no league of the game's (Norway,
   Sweden, the Dominican Republic, New Zealand, the USL under Liga MX) keeps its rounds through
   the New Year close: phases 30 and a first fixture whose matches the game has meanwhile given to
   other competitions (2026-10-13, y2 day 51: 111 with first fixture 0xc11 pointing at match
   0x5ed2, now regulation 163; 0 match records of 111, 144, 199, 200, 201, 250 in the table, 182
   of 62 that has a mate). It read as "already in a season" on day 41 and played no season at all
   (GitHub #124 again). A league in a season has match records, played or not, until the
   teardown, so rounds with none behind them are last season's. The match table's place and size
   are read off the July teardown's own walk, as fl26swiss does. -1: the table is not where it was. */
#define MATCH_BASE_SITE 0x13146e8
#define MATCH_CAP_SITE  0x131471b
#define MATCH_STRIDE    0x254
static int league_matches(uint16_t id)
{
  const unsigned char* bs = (const unsigned char*)(uintptr_t)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(uintptr_t)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0x48 || bs[1] != 0x8d || bs[2] != 0x88 || cs[0] != 0x81 || cs[1] != 0xff) return -1;
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  const unsigned char* blk = owner ? (const unsigned char*)owner[0x48 / 8] : 0;
  if (!blk || !cap || cap > 200000) return -1;
  int n = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m != 0xffff && *(const uint16_t*)(m + 4) == id) n++;
  }
  return n;
}
/* B555/B546: the match records of competition id dated in calendar year `year` in a table of cap
   records (+4 u16 regulation, +8 u16 year, as the fixture list reads them; a free slot starts 0xffff) */
static int table_year_count(const unsigned char* tbl, uint32_t cap, uint16_t id, int year)
{
  int n = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = tbl + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m != 0xffff && *(const uint16_t*)(m + 4) == id && *(const uint16_t*)(m + 8) == year) n++;
  }
  return n;
}
/* the same in the game's table; -1: the table is not where it was */
static int matches_in_year(uint16_t id, int year)
{
  const unsigned char* bs = (const unsigned char*)(uintptr_t)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(uintptr_t)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0x48 || bs[1] != 0x8d || bs[2] != 0x88 || cs[0] != 0x81 || cs[1] != 0xff) return -1;
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  const unsigned char* blk = owner ? (const unsigned char*)owner[0x48 / 8] : 0;
  if (!blk || !cap || cap > 200000) return -1;
  return table_year_count(blk + base, cap, id, year);
}
static int live_rounds(uint16_t id, const unsigned char* rec)
{
  if (!has_rounds(rec)) return 0;
  if (!calyr(id) || league_matches(id) != 0) return 1;
  logf("register_all: %u has rounds but no match left in the table -- last season's, let in", id);
  return 0;
}

/* ---- B488: "already in a season", from what the save holds as well as from memory ----
 *
 * 16.11.2026, a tester on FL 2027 with the GigaPack (318 leagues): new Master League, saved on
 * the hub before the first registration day (1 August, day 213), the game quit, the save loaded.
 * On 1 August register_all appended 110 of ours a second time ("flagged in a season but has no
 * table -- appended"), against 2 in a career built in the same run: 81 January-December leagues
 * and 29 split parents (kind 6). Both were held out only by this module's memory, which a load
 * does not bring back:
 *   - a January-December league is not in a season on 1 August of the career's first year at all
 *     (it starts after New Year); g_cal_midseason said so, set by the July list of the career's
 *     creation. Loaded, it was 0. Now unknown, and then read off the game date (see above).
 *   - a split parent has no rounds and no table of its own (its fixtures are its phases'), so only
 *     g_door_yes knew the builder had let it in at creation. What the save does hold is the
 *     season enter_season gave it: +0x2fc names the year, the competition's standings header has
 *     the sub-record of that year, and none of its tables is final yet. The July teardown puts
 *     +0x2fc back to 0xffff for everyone it closes, and a season over has a final table, so a
 *     competition with that is in THIS season, not last.
 * The second test is asked only of an id that is about to be appended anyway (flagged, and none of
 * the other reasons), so every case the earlier fixes let in -- a league flagged by its parent and
 * never entered (GitHub #19: +0x2fc 0xffff), a January-December league after its New Year close
 * (+0x2fc reset, its matches gone), last season's rounds (B253) -- still goes in.
 *
 * The reasons, in the order they are asked (the first that holds is the one counted). */
enum { JOIN_IN = 0,          /* not in a season: appended */
       JOIN_ROUNDS,          /* rounds with matches behind them (live_rounds) */
       JOIN_TABLE,           /* a table, for an August-May league */
       JOIN_DOOR,            /* the door said YES since the last July list (memory) */
       JOIN_MIDSEASON,       /* a January-December league between the July list and New Year (memory) */
       JOIN_MIDSEASON_DATE,  /* the same, read off the game date: the memory is unknown (a load) */
       JOIN_SAVED_SEASON,    /* entered into a season that is still running, as the save holds it */
       JOIN_NREASONS };
static const char* const JOIN_WHY[JOIN_NREASONS] = {
  "appended", "rounds", "table", "door", "mid-season", "mid-season by date", "season in the save" };
typedef struct {
  int flagged;     /* +0x304 bit 8 */
  int cal;         /* a January-December league of ours (calyr) */
  int rounds;      /* live_rounds() */
  int table;       /* has_table() */
  int door;        /* g_door_yes */
  int midseason;   /* g_cal_midseason: 1, 0, or -1 unknown */
  int month;       /* the game's month, 1..12, or -1 unread */
} join_facts_t;
/* Pure: no game memory but what `saved` reads (tested by test_join_already.c). `saved(id)` is
   only called when every other reason has failed: it walks the standings header. */
static int join_why(const join_facts_t* f, uint16_t id, int (*saved)(uint16_t))
{
  if (!f->flagged) return JOIN_IN;
  if (f->rounds) return JOIN_ROUNDS;
  if (!f->cal && f->table) return JOIN_TABLE;
  if (f->door) return JOIN_DOOR;
  if (f->cal) {
    if (f->midseason > 0) return JOIN_MIDSEASON;
    if (f->midseason < 0 && f->month >= 7) return JOIN_MIDSEASON_DATE;
  }
  if (saved && saved(id)) return JOIN_SAVED_SEASON;
  return JOIN_IN;
}
/* SPLIT-TABLE-YEAR (FL Testovi 23.11.2026, GigaPack 1.0, a Master League with Vojvodina loaded on
 * 15 September): the season-end pass the game runs at New Year for the January-December groups
 * came through mover_pre -> ensure_tables, which finalised the season of EVERY August-May league
 * of ours ("table finalised: 245 season 2026" on 1 January). A split parent (SuperLiga Srbije 245,
 * Albania 199, 217, 398 ...) has no rounds and no table of its own, so after a load (the door's
 * memory gone) the next register_all of the winter -- 15 January, a league cup's pre-round
 * entering -- asked season_live, found the 2026 sub-record final and appended the parent again:
 * a 2027 season opened under its header with empty tables, and the game reads a competition's
 * table from its latest season, so the regular phase 903 showed no table on the hub, the
 * results' table screen waited for it for ever (the hang), and the groups started from no points
 * (847 / 890 "its phase over: 0 table row(s)"). Dump of 15.01: header 0xf2 slot 2026 with
 * 245/903 at 14 rows, slot 2027 with 245/903 at 0.
 * An August-May league of ours ends with the European group at the end of June (fl26augseason),
 * never at New Year:
 *   - ensure_tables finalises it only from May to August (an unread month: as before);
 *   - a final sub-record of such a league before July is that New Year close of older modules (a
 *     save made with them), not a season over: still its season. */
static int aug_may_finalise_now(int cal, int month)
{
  return cal || month < 1 || (month >= 5 && month <= 8);
}
static int saved_season_live(int fin, int cal, int month)
{
  if (fin == 0) return 1;
  return fin == 1 && !cal && month >= 1 && month <= 6;
}
static int game_month(void);
static int game_date(void);
static int season_live(uint16_t id);
static int g_why_lines = 0;   /* per-id lines of the B488 reasons, per season start like g_reg_logged */

vec16_t* join_pre(vec16_t* in)
{
  g_stat[0]++;
  timeline_check("register_all", 0);
  log_tables();
  watch_log("season build", in, 0);
  int n = 0;
  if (in && in->b && in->e >= in->b) {
    n = (int)(in->e - in->b);
    if (n > MAX_LIST - MAX_IDS) {
      /* Refuse rather than truncate: a shortened list would silently drop a shipped
         competition out of the season, which is exactly what we must never do. */
      logf("register_all: vector has %d ids, too long to extend -- passed through untouched", n);
      g_stat[2]++;
      return in;
    }
    memcpy(g_list, in->b, (size_t)n * 2);
  }

  int added = 0, already = 0, added_cal = 0;
  int why_n[JOIN_NREASONS] = {0}, flagged_in = 0;
  int month = g_cal_midseason < 0 ? game_month() : -1;   /* B488: read once, only when needed */
  for (int i = 0; i < g_nids; i++) {
    int dup = 0;
    for (int j = 0; j < n; j++) if (g_list[j] == g_ids[i]) { dup = 1; break; }
    if (dup) continue;
    const unsigned char* rec = find_record(g_ids[i]);
    /* In a season now = the runs-this-season flag (+0x304 bit 8). The season year at +0x2fc
       outlives the season: a league closed at New Year keeps it, and was then never let
       back in (2026-09-23: 49 and 60 played no second season, no table at the rollover). */
    /* ... but only when it has the table to show for it. A league of ours below one of the
       game's own (a Chilean second division below 67) is flagged when the game starts its
       parent's season and is never given a table or a match: skipping it left it empty all
       season (GitHub issue #19). Such a league goes in like any other -- unless the door has
       already let it in this season and only its table is still to come. */
    /* A calendar-year league of ours goes by its rounds, not its table: see has_rounds. */
    /* ... and so does every league of ours while it has them. The door's memory is gone after
       a load, and in the first season nobody has a table yet, so the first registration day
       after a load let every one of our leagues in a second time: two schedules, each round
       played twice, 121 points in League One (2026-10-01, loaded at day 232; rec 4020 and
       rec 11026 both 22 rounds of Liga A). The rounds are in the save, the memory is not. */
    /* B488: and what the save holds where the memory is gone -- see join_why. The facts are
       taken in the order join_why asks them, each only when the ones before it said no, as the
       || chain here did (live_rounds walks the match table, has_table calls the game). */
    join_facts_t f = { 0 };
    f.flagged = rec && ((*(const uint32_t*)(rec + 0x304) >> 8) & 1);
    f.cal = calyr(g_ids[i]);
    f.midseason = g_cal_midseason; f.month = month;
    if (f.flagged) {
      f.rounds = live_rounds(g_ids[i], rec);
      if (!f.rounds && !f.cal) f.table = has_table(g_ids[i]);
      if (!f.rounds && !f.table) f.door = g_ids[i] < ID_SLOTS && g_door_yes[g_ids[i]];
    }
    int why = join_why(&f, g_ids[i], season_live);
    why_n[why]++;
    if (why != JOIN_IN) {
      already++;
      if (why >= JOIN_MIDSEASON_DATE && g_why_lines++ < 400)
        logf("register_all: %u is flagged and has no table -- not appended: %s", g_ids[i], JOIN_WHY[why]);
      continue;
    }
    if (f.flagged) {
      flagged_in++;
      logf("register_all: %u is flagged in a season but has no table -- appended", g_ids[i]);
    }
    g_list[n++] = g_ids[i]; added++;
    if (calyr(g_ids[i])) added_cal++;
  }
  /* B318: the cups of a January-December country of ours, behind its leagues (see g_extra_yes).
   * B555/B546 (dingodrum, drusinho, erick; 04.12.2026): g_extra_yes is memory only. Saved between
   * the New Year build (the builder let 23 of the 60 in, each with this year's rounds) and the first
   * calendar register_all, quit and loaded, it was all 0 and all 60 went in again: those 23 had two
   * editions this year, the builder's (ids 1292xx-1298xx in the GigaPack, its later rounds never
   * given clubs, "to be decided" on their days -- the day stood still) and ours. What the save
   * holds is the edition itself: a cup with a match dated this year is in this year already. */
  int ny = game_date(), kept_saved = 0;
  ny = ny >= 0 ? ny / 365 : -1;
  for (int i = 0; added_cal && i < g_nbuilder_extra && n < MAX_LIST; i++) {
    uint16_t id = g_builder_extra[i];
    if (g_extra_yes[i]) continue;
    int dup = 0;
    for (int j = 0; j < n; j++) if (g_list[j] == id) { dup = 1; break; }
    unsigned char* rec = (unsigned char*)find_record(id);
    if (dup || !rec) continue;
    if (ny > 0 && matches_in_year(id, ny) > 0) {
      g_extra_yes[i] = 1;
      if (kept_saved++ < 64) logf("register_all: calendar cup %u has this year's (%d) matches in the save -- already in, not appended (B555)", id, ny);
      continue;
    }
    uint32_t* fl = (uint32_t*)(rec + 0x304);
    if (!((*fl >> 8) & 1)) *fl |= 1u << 8;
    logf("register_all: calendar cup %u behind our January-December leagues -- appended", id);
    g_list[n++] = id; added++;
  }
  g_vec.b = g_list; g_vec.e = g_list + n; g_vec.c = g_list + MAX_LIST;
  g_stat[1] += (uint32_t)added;

  /* First few builds only: say what the game had, so the log shows whether the shipped
     stand-alone leagues were in the list at all. That is still an open question. */
  if (g_stat[0] <= 4) {
    char buf[240]; int p = 0;
    for (int j = 0; j < n - added && p < (int)sizeof buf - 8; j++)
      p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", g_list[j]);
    buf[p] = 0;
    logf("register_all %u: game gave %d ids [%s], we appended %d -> %d (%d of ours already in a season)",
         g_stat[0], n - added, buf, added, n, already);
  }
  /* B488: one line a tester can send -- how many of ours were already in, why, and what the
     January-December memory was. A run of "appended" here after a load is the bug. */
  if (why_n[JOIN_IN] || why_n[JOIN_MIDSEASON_DATE] || why_n[JOIN_SAVED_SEASON] || g_stat[0] <= 4) {
    int d = game_date();
    logf("register_all %u (day %d): ours %d appended (%d flagged), %d already in a season -- rounds %d, table %d, "
         "door %d, mid-season %d, mid-season by date %d, season in the save %d; January-December memory %s (month %d); "
         "%d calendar cup(s) behind them",
         g_stat[0], d >= 0 ? d % 365 : -1, why_n[JOIN_IN], flagged_in, already, why_n[JOIN_ROUNDS], why_n[JOIN_TABLE],
         why_n[JOIN_DOOR], why_n[JOIN_MIDSEASON], why_n[JOIN_MIDSEASON_DATE], why_n[JOIN_SAVED_SEASON],
         g_cal_midseason < 0 ? "unknown" : g_cal_midseason ? "mid-season" : "New Year passed", month,
         added - why_n[JOIN_IN]);
  }
  return &g_vec;
}

/* ---- observation only ---- */
/* Which door a competition comes through matters more than the fact that it arrives.
   enter_season has two callers, and one of them -- the wrapper at 0x141590420 -- has four
   of its own, each reached from a different part of the season build. Measured on
   2026-09-22: of our 41 leagues exactly eight enter a season, and those eight have nothing
   in common in their own record, so the difference must be in who asks for them.

   `ret` is enter_season's own return address. When it is the call inside the wrapper, the
   wrapper's return address is still on the stack -- the wrapper pushes rsi and subtracts
   0x20 before calling, so its own return address sits 0x30 further up -- and that one names
   the real call site. */
/* Lines per season start, not per process: a second career in the same run logged none of its
   entries (GitHub #124, the Poland log: door YES and then silence, the cap long spent). The July
   list starts the count again. */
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

/* ---- the builder's include list ----
 *
 * The executable's calendar-year list contains the shipped national/super cups
 * (55/97/127/164/165), but an added cup cannot appear in that compiled table.
 * The loader gives such cups to us separately from g_ids; on the calendar-year
 * builder only, append them to a private copy of the include vector. */
vec16_t* bld_pre(uint64_t ctx, uint64_t events, vec16_t* inc)
{
  (void)ctx; (void)events;
  g_stat[4]++;
  moved_conf_back(0, "a build without its door");
  int n = (inc && inc->b && inc->e >= inc->b) ? (int)(inc->e - inc->b) : 0;

  /* An August world's builder admits the European leagues, and shipped id 2 (England D1)
     is always among them; a calendar-year world's builder never lists it. */
  g_euro_build = 0;
  g_solo_build = n == 0;
  int calendar_build = 0;
  g_cal_build = 0;
  for (int j = 0; j < n; j++) {
    uint16_t id = inc->b[j];
    if (id == 2) g_euro_build = 1;
    if (id == 55 || id == 97 || id == 127 || id == 164 || id == 165)
      calendar_build = 1;
  }
  g_cal_build = calendar_build;
  if (calendar_build) { memset(g_extra_yes, 0, sizeof g_extra_yes); memset(g_calcup_given, 0, sizeof g_calcup_given); }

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

  /* the July build: the moved competitions, with UEFA's code (see MOVED) */
  uint16_t extra[2 * MAX_IDS + MOVED_N]; int ne = 0, nmoved = 0, njuly = 0;
  if (calendar_build)
    for (int i = 0; i < g_nbuilder_extra; i++) extra[ne++] = g_builder_extra[i];
  /* the July build: the super cups of our August-May leagues (B234) */
  if (g_euro_build)
    for (int i = 0; i < g_njuly; i++) {
      uint16_t id = g_july_extra[i];
      unsigned char* rec = (unsigned char*)find_record(id);
      if (!rec) continue;
      /* B365: a league of ours in a region the exe holds to the calendar year and the world file
         to August (J3 430, Saudi Second Division 944) is left off the July list like the super
         cups, and played its first season only. It keeps its own confederation, and goes in
         only with last season's clubs still listed -- an empty one would enter with nobody. */
      int league = *(uint32_t*)(rec + 0x84) == 1;
      if (league && listed_n(rec) < 2 && july_relist(id) < 2) { logf("July league %u: no clubs listed -- left out of the build", id); continue; }
      uint32_t* meta = (uint32_t*)(rec + 0x300);
      uint32_t own = (*meta >> 25) & 0xf;
      if (own != 1 && !league) {
        g_july_was[i] = (uint8_t)(0x80 | own);
        *meta = (*meta & ~(0xFu << 25)) | (1u << 25);
      }
      /* the builder shows the door only the listed ids whose runs-this-season flag is set, and
         the July teardown leaves ours clear (2026-10-26: on the list, never at the door) */
      uint32_t* fl = (uint32_t*)(rec + 0x304);
      if (!((*fl >> 8) & 1)) {
        *fl |= 1u << 8;
        logf("July %s %u: runs-this-season flag was clear -- set for the build", league ? "league" : "super cup", id);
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

/* Where the regulation records start: the displacement fl26caps wrote into the cmp at
 * 0x1415435a9 (`cmp word [rdx+r13+disp32], bx`, the site fl26regfast reads too), so the DLL
 * follows whichever caps set is installed. REG_ARRAY_OFF is only the fallback for when the
 * bytes there are not that cmp. */
#define REG_DISP_RVA 0x15435a9
static uint32_t reg_off(void)
{
  const unsigned char* p = (const unsigned char*)(uintptr_t)(g_base + REG_DISP_RVA);
  if (p[0] == 0x66 && p[1] == 0x42 && p[2] == 0x39 && p[3] == 0x9c && p[4] == 0x2a)
    return *(const uint32_t*)(p + 5);
  return REG_ARRAY_OFF;
}

/* ---- observation only: what the door answered, and the record it looked at ----
 *
 * The record is found by walking the regulation array ourselves. An earlier build asked the
 * game's own lookup 0x1414bc860 for it, and two runs in a row then died at the manager-settings
 * step in the protector's obfuscated code with every register garbage (0x1484ed4c0, then
 * 0x1531cc313). That crash family is known to strike there without any observer installed, so
 * this is not proof the call was to blame -- but an observer that runs no game code at all
 * cannot be, and reading 0x314-byte rows costs nothing. */
static const unsigned char* find_record(uint16_t cid)
{
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  if (!owner) return 0;
  const unsigned char* block = (const unsigned char*)owner[0x48 / 8];
  if (!block) return 0;
  /* All 600 rows are walked rather than the live count: the count's offset differs between
   * caps sets (0x2bc5de8 under ...-mlcopy, 0x3b20888 under ...-fixtures) while the array's
   * does not, and an unused row has id 0, which no competition of ours carries. */
  const unsigned char* rec = block + reg_off();
  for (uint32_t i = 0; i < REG_CAP; i++, rec += REG_STRIDE)
    if (*(const uint16_t*)rec == cid) return rec;
  return 0;
}

/* Called before the door. Our leagues are August-May leagues, but three of them reuse
 * shipped calendar-year ids (49, 60, 162) and the builder admits those at creation as if
 * they were mid-season: they got a season year on the spot, a second schedule when
 * register_all admitted them again on day 41, and an end-of-season pass on day 116 over
 * empty standings. So when the builder is the caller, the door says no to ours -- the
 * builder treats a refusal as an ordinary skip -- and they enter on day 41 with the rest.
 * Returns nonzero to refuse without running the door. */
/* A split's regular phase entering through register_all has its clubs listed (+0x170, the
 * same handles as its total) but a club count of 0 (+0x308 bits 16-22), and is scheduled with
 * nothing (measured 2026-09-29 on an Apertura phase: 0 matches). Scotland's regular phase,
 * which the builder admits at creation, reads count 12 over its 12 handles. So an added league
 * that comes to the door with a full list, as long as its configured size (+0x30c), and a
 * count of 0 gets the count set to the list's length first -- the one field the game's own
 * setter 0x1414ca080 writes. A league whose count is already set is not touched. */
static uint32_t listed_n(const unsigned char* rec)
{
  uint32_t n = 0;
  while (n < 48 && *(const uint32_t*)(rec + 0x170 + 4 * n) != 0xffffffffu) n++;
  return n;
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

/* A club in a regulation's list is the team id in bits 14 and up and the club's place in the
 * team array (its row) in bits 0-13, and the game's team lookup 0x1414bb580 can take the record
 * by the row alone. A split phase of ours that one GitHub report (#37, Venezuela) and one
 * Evo-Web report (Egypt) showed with the user's club's name on every row over the right
 * badges -- a match of two of them "between users", never played -- is what a list with the
 * right ids and the wrong rows looks like (fl26swiss canon_club has the whole case). So before
 * the door schedules one of ours, each value whose row does not hold its own record is given
 * the row of the one team record that has the same id and sits at its own row. A value that
 * already names its record, or an id no single record answers for, is left as it is, so a list
 * the game reads right is never changed; the log says which. The array's place, count and
 * stride are read off 0x1414bb580 (at 0x1414bb5fa), where the runtime patch set moves them. */
#define TEAMLOOK_SITE 0x14bb5fa
#define TEAM_STRIDE   0x690
/* lab 21/11/2026 (from the 0.3.0 lab): a team id's handle as the team array has it (its own row), 0 when no single
   record answers -- the reserve and late lists' clubs are given as ids */
static uint32_t canon_h(uint32_t h)
{
  const unsigned char* c = (const unsigned char*)(uintptr_t)(g_base + TEAMLOOK_SITE);
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  if (!blk || c[0] != 0x8b || c[1] != 0x83 || *(const uint32_t*)(c + 16) != TEAM_STRIDE) return 0;
  uint32_t nt = *(const uint32_t*)(blk + *(const int32_t*)(c + 2));
  const unsigned char* arr = blk + *(const int32_t*)(c + 9);
  if (!nt || nt > 0x3fff) return 0;
  uint32_t got = 0; int hits = 0;
  for (uint32_t j = 0; j < nt; j++) {
    uint32_t v = *(const uint32_t*)(arr + (size_t)j * TEAM_STRIDE);
    if ((v >> 14) == (h >> 14) && (v & 0x3fff) == j) { got = v; hits++; }
  }
  return hits == 1 ? got : 0;
}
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

/* B253: a calendar-year league keeps its rounds from one season to the next (the rounds of the
 * round table, 0x208 a record, that its regulation lists at +0x88), and the door builds the new
 * season into them. A round holds 16 slots (+0x10 of a slot: tie << 22, 0x1f = free) and its
 * count (+0x204, low 26 bits; the round's key is the top 6), and the builder takes the slot of the
 * tie if one is there, else a free one, else none. So the slots stay those of the seasons before,
 * the match ids in them name matches the table has since given other competitions, and the
 * dating pass 0x141350b40, which walks the slots, dates those matches instead of the league's
 * own. Measured 2026-10-27 on a 2040 build (M2400S world, exe 2.2): the Swedish Premier (144)
 * had all 16 slots of every round taken, its slots naming the matches of 111 (203 below), 130 of
 * its 240 matches without a date and never played; 111, 199, 200, 201 and 250 the same, and 98
 * played on the dates of the league whose slots named its matches. A league of the July builder
 * comes with rounds the teardown has emptied (146: 9 slots in each round, its own matches), and
 * a calendar-year league gets the same: before the door, a league that has rounds and no match
 * left in the table (its last season's are gone, so the rounds are last season's) has its rounds'
 * slots set free and their counts to 0. Each round keeps its record, its key and its place in
 * the regulation, so the builder finds it as before and fills it with this season's matches.
 * The round table's place and size are read off the round allocator 0x141579db0. */
#define ROUND_BASE_SITE 0x1579e38   /* lea rdi, [rsi + table]          */
#define ROUND_CAP_SITE  0x1579e2e   /* cmp ebx, records                */
#define ROUND_STRIDE    0x208
#define ROUND_SLOTS     16
#define ROUND_KO_KEY    0x20        /* league round keys are below; knockout 46..54, free 0x37 */
/* Round gi of cid: -1 if it is not cid's, is free or holds nothing; else its slots in use. */
static int round_held(unsigned char* table, uint32_t cap, uint32_t gi, uint16_t cid, unsigned char** out)
{
  if (gi >= cap) return -1;
  unsigned char* rd = table + (size_t)gi * ROUND_STRIDE;
  uint32_t w = *(const uint32_t*)(rd + 0x204);
  if (*(const uint16_t*)rd != cid || (w >> 26) >= ROUND_KO_KEY) return -1;   /* knockout rounds and free ones (0x37) stay */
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
  /* the match table is walked only for a league whose rounds hold something */
  int held = 0;
  for (uint32_t s = 0; s < n && !held; s++)
    held = round_held(blk + base, cap, *(const uint32_t*)(rec + 0x88 + 4 * s), cid, 0) >= 0;
  if (!held || league_matches(cid) != 0) return;  /* a season in the table (or no table): leave it */
  for (uint32_t s = 0; s < n; s++) {
    unsigned char* rd = 0;
    int used = round_held(blk + base, cap, *(const uint32_t*)(rec + 0x88 + 4 * s), cid, &rd);
    if (used < 0) continue;
    uint32_t w = *(uint32_t*)(rd + 0x204);
    for (int k = 0; k < ROUND_SLOTS; k++) {
      uint32_t* sl = (uint32_t*)(rd + 4 + 0x20 * k);
      sl[0] = sl[1] = sl[2] = 0xffffffffu;           /* clubs, the two legs' match ids */
      for (int j = 3; j < 8; j++) sl[j] = 0x07f7ffffu;
    }
    *(uint32_t*)(rd + 0x204) = w & 0xfc000000u;
    freed++; slots += used;
  }
  if (freed)
    logf("door(%u): %u of %u round(s) still held last season's slots (%u, no match of it left) -- set free",
         cid, freed, n, slots);
}

static void rg_reapply(uint16_t cid);   /* lab 21/11/2026: the regional mover's lists again at the door */
static void rg_ext_door(uint16_t cid);  /* lab 02/12/2026: the same for the LPF, a league of the game's */
static int rg_all_pool(uint16_t cid);
static int rlate_door(uint16_t cid);    /* a league entering mid-season when fl26swiss opens it */
static int rsleep_is(uint16_t cid);
static int rzf_empty(uint16_t cid);     /* lab 03/12/2026: a zone left with no clubs this season (rzfit) */
int door_pre(uint64_t id, uint64_t ret)
{
  uint16_t cid = (uint16_t)id;
  free_stale_rounds(cid);
  /* B333: a calendar cup's clubs go in before its door, not after: the entry draws the rounds
     from the list it finds, and clubs given after a YES stood in the draw with no match played
     (06.11.2026: Suomen Cup 569, twelve clubs on 20 April and rounds 65 and 107 gone by) */
  for (int i = 0; i < g_nbuilder_extra; i++)
    if (g_builder_extra[i] == cid) cal_cup_give(i);
  if (ours(cid)) { timeline_check("door", 0); rg_reapply(cid); canon_listed(cid); count_listed(cid); }
  else { rg_ext_door(cid); rg_reapply(cid); }   /* a league of the game's in a regional pyramid (RGF_EXT): lab 02/12/2026 the LPF's
                                                  New Year pass list and slots (rg_ext_door, tested in game), then 30/11/2026 the
                                                  mover's list for any other list it holds (rg_reapply: nothing when it holds it) */
  if (ours(cid) && rlate_door(cid)) return 1;
  if (ours(cid) && rsleep_is(cid)) { logf("door(%u) refused by us: asleep (its placeholder clubs only)", cid); return 1; }
  if (ours(cid) && rzf_empty(cid)) { logf("door(%u) refused by us: a zone with no clubs this season (rzfit)", cid); return 1; }
  if (ours(cid) && rg_all_pool(cid)) { logf("door(%u) refused by us: it holds only reserve-list clubs", cid); return 1; }
  int at_builder = ret == g_base + BLD_RET_RVA;
  /* A calendar-year league of ours never enters with the July builder: its rounds start in
   * February, and New Year would close it before the first one. It joins on day 41.
   * All of that holds for a calendar-year world only. Since fl26augseason a career in
   * one of our leagues builds an August world: the builder admits every European league at
   * creation, ours included, and the first fixtures are the next day -- there is no later
   * registration day to wait for. Refusing there left 38 leagues out (2026-09-22, 22:27).
   * League/Cup mode (an empty include list) has neither: the game's answer (B530). */
  /* 01/12/2026 (#178, the user: "why day 41?"): the New Year build (the calendar-year include list) asks the door for every
     January-December league of ours, after the regional mover and the New Year close -- let them in there, with the
     game's own calendar-year leagues: their season (rounds, table, fixtures) from day 1, no last year's table until
     February, no black hub. Day 41 then finds them in a season (rounds; g_door_yes) and leaves them out. The July
     (European) build still refuses them below. Only in a world with a regional pyramid (fl26_join_regional): every
     other world keeps day 41. */
  if (ours(cid) && calyr(cid) && g_cal_build && !g_euro_build && rg_active()) {
    static int said_cb = 0;
    if (said_cb++ < 400) logf("door(%u): a January-December league -- let in with the New Year build (day 1, not 41)", cid);
    return 0;
  }
  int rule = door_rule(ours(cid), at_builder, ours(cid) ? calyr(cid) : 0, g_euro_build, g_solo_build);
  if (rule == DOOR_GAME) {
    if (ours(cid) && at_builder && g_solo_build) {
      static int said;
      if (said++ < 40) logf("door(%u): a one-competition build (League/Cup mode) -- the game's answer (B530)", cid);
    }
    return 0;
  }
  g_stat[6]++;
  if (rule == DOOR_CALYR)
    logf("door(%u) refused by us: a January-December league, it joins on day 41", cid);
  else
    logf("door(%u) refused by us: the builder asked at creation; it enters via register_all instead", cid);
  return 1;
}

void door_post(uint64_t id, uint64_t result, uint64_t ret)
{
  uint16_t cid = (uint16_t)id;
  g_stat[5]++;
  if (cid < ID_SLOTS && g_moved_conf[cid]) moved_conf_back(cid, (result & 0xff) ? "the door said YES" : "the door said no");
  for (int i = 0; i < g_njuly; i++)
    if (g_july_extra[i] == cid) {
      if (g_july_was[i]) moved_conf_back(cid, (result & 0xff) ? "the door said YES" : "the door said no");
      logf("door(%u) -> %s  July extra of ours", cid, (result & 0xff) ? "YES" : "no");
    }
  for (int i = 0; i < g_nbuilder_extra; i++)
    if (g_builder_extra[i] == cid) {
      if (result & 0xff) g_extra_yes[i] = 1;
      logf("door(%u) -> %s  calendar cup of ours  from %llx", cid, (result & 0xff) ? "YES" : "no",
           (unsigned long long)ret);
    }
  if (!(result & 0xff)) g_stat[6]++;
  if (!ours(cid) && !control(cid)) return;
  if (ours(cid)) g_stat[7]++;
  if (ours(cid) && (result & 0xff) && cid < ID_SLOTS) g_door_yes[cid] = 1;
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

/* ---- observation only: who takes a league of ours out of its season ----
 *
 * Measured 2026-09-23: at New Year five of our leagues (76, 93, 94, 96, 98) lose the season
 * flag and all their clubs, and nothing lets them back in until the next July. Their ids are
 * on the builder's calendar-year include list, but the builder only calls the door for ids
 * whose flag is still set, so something cleared it first. The flag has one setter,
 * 0x1414ca020, with seven callers; this logs which one fires for our ids, plus the exe
 * addresses found higher on the stack as a rough backtrace. */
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

/* BEFORE-hook on the setter: every volatile register it reads is put back. */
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
    "lea  0x58(%rsp), %r8\n"     /* entry rsp: 0x20 + 7 pushes */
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

/* ---- the second thing this module changes: New Year must not close our leagues ----
 *
 * Measured 2026-09-23 with the flag-setter observer: on 1 January 0x141363210 (called once,
 * from the daily scheduler at 0x141314743) walks a list of calendar-year competitions and
 * closes every one that has a season -- 0x141363040, then 0x141363170, which clears the
 * season flag. Five of our leagues (76, 93, 94, 96, 98) and 162 reuse shipped calendar-year
 * ids, so they were closed half-way through their August-May season, and nothing let them
 * back in until July. Worse, at the July rollover they had no season object, and the
 * season-end filter sends a whole group down its no-movement path for one such competition.
 *
 * Our leagues end with the European group on day 181 (fl26augseason puts their regions
 * there), never on 1 January, so the list this function receives is handed on without our
 * ids. The game's own ids are kept, in order; the caller's vector is not touched. */
static uint16_t g_close_list[MAX_LIST];
static vec16_t  g_close_vec;
vec16_t* close_pre(vec16_t* in)
{
  if (!in || !in->b || in->e < in->b) return in;
  int n = (int)(in->e - in->b), k = 0, dropped = 0;
  if (n > MAX_LIST) return in;
  /* The builder also closes the previous season through here at the July rollover, with
     the European list (it starts with 2). Ours must close there like everyone else: a
     league kept open was never re-admitted and played the new season without a table. */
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

/* CALL-style hook on the builder: same frame discipline as join_handler. The builder's first
 * two instructions spill r8 and rdx into its caller's home space, which here is our 0x28 area. */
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

/* CALL-style hook on the door: run it, then report what it said. Its own home stores
 * ([rax+8], [rax+0x10] with rax = its entry rsp) land in our 0x28 area. */
__attribute__((naked)) void door_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %rcx, %rdi\n"   /* ctx */
    "mov  %rdx, %rsi\n"   /* id */
    "movzx %si, %ecx\n"
    "mov  0x48(%rsp), %rdx\n"   /* our return address = the door's caller (4 pushes + 0x28) */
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
    "xor  %eax, %eax\n"   /* refused: the door's own 'no' */
    "2:\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

/* CALL-style hook on register_all. Entry rsp = 8 mod 16; four pushes leave it at 8, and the
 * sub of 0x28 brings it to 0, so the two calls below are made from an aligned stack and the
 * callee home space lies inside our own 0x28 area rather than the real caller frame. */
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

/* 05/12/2026 (the user: Colombia's Liga BetPlay played the game's own playoffs, 160 and 161, beside ours -- LI1 Fase final,
   LI2 Quadrangulares/Final -- two champions a half): `jline fl26_join_rblock <id> ...` -- competitions that never enter a season.
   enter_season is answered false without the game's call, from any caller: no season, no table, no matches. */
#define RBLOCK_MAX 16
static uint16_t g_rblock[RBLOCK_MAX]; static int g_nrblock = 0;
__declspec(dllexport) int fl26_join_rblock(const uint32_t* v, int n)
{
  g_nrblock = 0;
  for (int i = 0; v && i < n && g_nrblock < RBLOCK_MAX; i++) g_rblock[g_nrblock++] = (uint16_t)v[i];
  logf("rblock: %d competition(s) barred from every season", g_nrblock);
  return g_nrblock;
}
int reg_block(uint64_t compid, uint64_t ret)
{
  uint16_t id = (uint16_t)compid;
  for (int i = 0; i < g_nrblock; i++)
    if (g_rblock[i] == id) {
      static int said = 0;
      if (said++ < 40) logf("rblock: enter_season(%u) from %llx refused (barred by the world)", (unsigned)id,
                            (unsigned long long)(ret - g_base));
      return 1;
    }
  return 0;
}

/* Around-hook on the registration funnel: rcx/rdx/r8 are handed on unchanged; reg_fix_pre may
   reset +0x2fc first and reg_post may repair a refused entry (both for ours at the door only). */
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
    "mov  0x48(%rsp), %rdx\n"      /* enter_season return address */
    "mov  0x78(%rsp), %r8\n"       /* if that was the wrapper: its caller */
    "call reg_pre\n"
    "mov  %rbx, %rcx\n"
    "mov  0x48(%rsp), %rdx\n"
    "call reg_block\n"             /* 05/12/2026: a competition the world bars (rblock): false, the game's call skipped */
    "test %eax, %eax\n"
    "jnz  1f\n"
    "mov  %rbx, %rcx\n"
    "mov  0x48(%rsp), %rdx\n"
    "call reg_fix_pre\n"
    "mov  %rbx, %rcx\n"
    "mov  %rsi, %rdx\n"
    "mov  %rdi, %r8\n"
    "call *g_tramp_reg(%rip)\n"
    "movzx %al, %r8d\n"            /* bool result -> reg_post, which may turn it into 1 */
    "mov  %rbx, %rcx\n"
    "mov  0x48(%rsp), %rdx\n"
    "call reg_post\n"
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

/* ---- promotion and relegation between calendar-year leagues of ours (B315) ----
 *
 * huliaanos 03.11.: Finland as a country of its own, four leagues January-December (`season 29
 * 1`), and at New Year nobody went up or down in any of them. Repro 04.11. (_FL26B315): every
 * 2025 season fully played (33/27/22/34 rounds), the 2026 lists of 11/49/60/61 the 2025 ones. The
 * teardown closes them with the New Year list (no league of the game's in region 29, see
 * teardown_pre), but the season-end pass that follows never has them: no "season end" line for
 * them, and fl26chain's apply found no INPUT entry for 49 ("entry missing"). So no mover ever
 * exchanged a pair of them -- not the game's (1-2, 3-4) and not fl26chain's (2-3), which works
 * on the pass's OUTPUT. Norway and Sweden in the modpack are the same case.
 *
 * So the exchange is done here, at the New Year teardown of such a region and before it runs,
 * while the tables are the season's last: for each pair the loader names (upper, lower, n: the
 * world's demote of the upper and promote of the lower, top-down), the last n of the upper's
 * table go down and the first n of the lower's table whose +0x628 is the "no parent" sentinel go
 * up, as the mover takes them, both lists written through set_clubs 0x141522b50 with the mover's
 * flag 1 and the league-slot byte swapped as the mover swaps it. A league whose table is not
 * a whole season (rows short of its list, or a club with fewer matches than another) moves
 * nobody. Only regions with no league of the game's: where there is one, the game's own pass
 * has the region (Saudi Arabia, 2026-09-29) and would write its lists after ours. If one of an
 * exchanged pair still reaches the mover that season, it goes down the no-movement path. */
#define CTABLE_RVA   0x1579b90  /* league_table(u16 id): rows of 20 bytes in rank order, count at +0x3c0 */
#define SETCLUBS_RVA 0x1522b50  /* set_clubs(u16 id, vec_u32* handles, u8 flag)                 */
#define CLUBREC_RVA  0x14bca80  /* club_record(block, handle) -> record or NULL                 */
#define NOPARENT_RVA 0x351ae44  /* the "no parent club" sentinel the mover compares +0x628 to   */
#define CAL_MAXCLUBS 48
typedef struct { uint32_t* b; uint32_t* e; uint32_t* c; } vec32_t;
typedef void (*setclubs_fn)(uint64_t id, vec32_t* v, uint64_t flag);
typedef unsigned char* (*ctable_fn)(uint64_t id);
typedef unsigned char* (*clubrec_fn)(unsigned char* block, uint64_t handle);
#define MAX_CPAIR 256   /* 64 until the league band: a world of ~150 countries has more January-December pairs */
/* skip: the upper's last `skip` clubs go to another group of the same set (huliaanos 26.11.2026:
   Ykkonen above three Kakkonen groups, one up from each -- 60's last to A, second last to B, ...) */
typedef struct { uint16_t up, low; uint8_t n, skip; } cpair_t;
static cpair_t g_cpair[MAX_CPAIR]; static int g_ncpair = 0;
static uint8_t g_cpair_done[MAX_CPAIR];   /* exchanged this New Year (reset by the July list) */
static int cal_exchanged(uint16_t id)
{
  for (int i = 0; i < g_ncpair; i++) if (g_cpair_done[i] && (g_cpair[i].up == id || g_cpair[i].low == id)) return 1;
  return 0;
}
/* B494 (17.11.2026): a pair closed here with a league of the game's in its region (Colombia's
   428<->960) is not exchanged here -- the game's season end and fl26chain have it. Said once, so
   the log shows who has it (the pair used to be skipped without a line). Only a log line. */
static void cal_left(const uint16_t* alone, int nalone, const uint16_t* withgame, int ngame)
{
  for (int i = 0; i < g_ncpair; i++) {
    const cpair_t* p = &g_cpair[i];
    int up_a = 0, up_g = 0, low_a = 0, low_g = 0;
    for (int j = 0; j < nalone; j++) { up_a |= alone[j] == p->up; low_a |= alone[j] == p->low; }
    for (int j = 0; j < ngame; j++) { up_g |= withgame[j] == p->up; low_g |= withgame[j] == p->low; }
    if (g_cpair_done[i] || !(up_a || up_g) || !(low_a || low_g) || !(up_g || low_g)) continue;
    logf("new year: %u<->%u -- a league of the game's in the region, left to the game's season end", p->up, p->low);
  }
}

/* n clubs each way between upper (ta: its table, la: its list) and lower; eligible(h) says whether
   a club of the lower may go up. The new lists go to la/lb. Returns the clubs moved each way, 0
   when nobody moves, -1 when a table is not a whole season (cal_whole), -2 when a club is not where its
   table puts it. Pure: no game memory, tested by test_cal_exchange.c. */
typedef int (*eligible_fn)(uint32_t h);
/* every club played, and none more than a few matches short: a match the calendar postponed and
   never fitted in again leaves its two clubs one short at the New Year (B315 run, 61 in 2026:
   32/33 of 34), and the mover does not hold a league back for it either */
static int cal_whole(const uint8_t* p, int r)
{
  int lo = 255, hi = 0;
  for (int k = 0; k < r; k++) { if (p[k] < lo) lo = p[k]; if (p[k] > hi) hi = p[k]; }
  int gap = hi / 8 > 2 ? hi / 8 : 2;
  return lo > 0 && hi - lo <= gap;
}
static int cal_swap(const uint32_t* ta, const uint8_t* pa, int ra, uint32_t* la, int* na,
                    const uint32_t* tb, const uint8_t* pb, int rb, uint32_t* lb, int* nb,
                    int n, int skip, eligible_fn eligible, uint32_t* down, uint32_t* up)
{
  if (n <= 0) return 0;
  if (skip < 0) skip = 0;
  if (ra < *na || rb < *nb || ra < 2 || rb < 2) return -1;
  if (!cal_whole(pa, ra) || !cal_whole(pb, rb)) return -1;
  if (n + skip >= ra || n >= rb) return 0;
  int nd = 0, nu = 0;
  for (int k = ra - skip - n; k < ra - skip; k++) down[nd++] = ta[k];
  for (int k = 0; k < rb && nu < n; k++) if (!eligible || eligible(tb[k])) up[nu++] = tb[k];
  if (nu < n) return 0;                  /* the mover: not enough eligible clubs, nobody goes up */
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
/* ---- B565: observation only -- the lists of a season of two tournaments of the game ----
 *
 * Colombia (FL 2027): the game's Liga BetPlay is a total 119 with halves 168 (Apertura) and 169
 * (Clausura); our Primera B 340 plays under 168, and nobody moves between them at New Year
 * (cal_exchange takes pairs of ours only; the game's season end moves nobody for 119). Before an
 * exchange is written for such a pair, three things must be seen in the game, not guessed:
 * whether the total holds a list of its own (+0x170), whether the halves' lists are refilled from
 * it when the new season is built, and whether the season-end pass after New Year writes any of
 * them again. The Lua passes the ids (the world's seasonsum lines and the leagues under their
 * halves); each is logged -- its list as team ids (handle >> 14), its table's rows and matches
 * played, and whether it is on the list the hook was given -- at the New Year teardown, at the
 * season-end mover and at a season build when it changed. Reads only; nothing is written. */
#define MAX_WATCH 16
static uint16_t g_watch[MAX_WATCH]; static int g_nwatch = 0;
static uint32_t g_watch_sig[MAX_WATCH];
static void watch_log(const char* when, const vec16_t* in, int always)
{
  if (!g_base || !g_nwatch) return;
  for (int i = 0; i < g_nwatch; i++) {
    uint16_t id = g_watch[i];
    uint32_t list[CAL_MAXCLUBS], club[CAL_MAXCLUBS]; uint8_t played[CAL_MAXCLUBS];
    int nl = find_record(id) ? cal_list(id, list) : -1;
    int rows = nl >= 0 ? cal_table(id, club, played) : 0;
    int lo = 255, hi = 0;
    for (int k = 0; k < rows; k++) { if (played[k] < lo) lo = played[k]; if (played[k] > hi) hi = played[k]; }
    if (!rows) lo = 0;
    int on = 0;
    if (in && in->b && in->e >= in->b) for (const uint16_t* q = in->b; q < in->e; q++) on |= *q == id;
    uint32_t sig = 2166136261u ^ (uint32_t)(nl + 1);
    for (int k = 0; k < nl; k++) sig = (sig ^ (list[k] >> 14)) * 16777619u;
    sig = (sig ^ (uint32_t)rows) * 16777619u;
    if (!always && sig == g_watch_sig[i]) continue;
    g_watch_sig[i] = sig;
    char buf[360]; int p = 0; buf[0] = 0;
    for (int k = 0; k < nl && p < (int)sizeof buf - 12; k++) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", list[k] >> 14);
    int d = game_date();
    logf("watch %s (day %d): %u %s, list %d [%s], table %d rows (played %d-%d)", when, d >= 0 ? d % 365 : -1, id,
         nl < 0 ? "no record" : on ? "on the list" : "not on the list", nl, buf, rows, lo, hi);
  }
}
/* ids: the competitions to watch (B565). Returns the number kept. */
__declspec(dllexport) int fl26_join_watch(const uint16_t* ids, int n)
{
  if ((!ids && n) || n < 0) return -1;
  if (n > MAX_WATCH) n = MAX_WATCH;
  for (int i = 0; i < n; i++) { g_watch[i] = ids[i]; g_watch_sig[i] = 0; }
  g_nwatch = n;
  logf("watching %d competition(s) at New Year and at the season builds (B565, observation only)", n);
  return n;
}

/* B365: the season's end empties such a league's list before the July build (a league of ours
   under one of the game's in France keeps it), so it is listed again from its own table -- last
   season's clubs, as the July build of every other league of ours has them; the season pass after
   the build moves the promoted and the relegated as usual. */
static int july_relist(uint16_t id)
{
  uint32_t club[CAL_MAXCLUBS]; uint8_t played[CAL_MAXCLUBS];
  int n = cal_table(id, club, played);
  if (n < 2) return n;
  for (int k = 0; k < n; k++) if (!club[k] || club[k] == 0xffffffffu) return 0;
  vec32_t v = { club, club + n, club + CAL_MAXCLUBS };
  ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(id, &v, 1);
  const unsigned char* rec = find_record(id);
  int now = rec ? (int)listed_n(rec) : 0;
  logf("July league %u: no clubs listed -- %d put back from its table (%08x first), %d listed now", id, n, club[0], now);
  return now;
}
/* closed[]: the ids this teardown closes for having no league of the game's in their region */
/* ==== lab 21/11/2026: the regional pyramid mover (rmove), the late league (rlate) of our 0.3.0 lab, ported to 0.4.0
   for Argentina (zones by region, relegation by filiation, the Interior born in 2027). ==== */
static int cpo_same(uint32_t a, uint32_t b) { return (a >> 14) && (b >> 14) ? (a >> 14) == (b >> 14) : a == b; }
static int cpo_find(const uint32_t* l, int n, uint32_t h) { for (int j = 0; j < n; j++) if (cpo_same(l[j], h)) return j; return -1; }
/* ---- a regional pyramid moved at New Year as a whole (rmove, lab 17/11/2026: Norway) ----
 *
 * Norway's leagues are groups (2. and 3. divisjon) and districts (4. divisjon) that the pair exchange cannot
 * move: one group above many, the play-offs deciding who goes where, reserve sides, districts whose size follows
 * the clubs that fall into them. The loader hands every league of the pyramid (fl26_join_regional):
 *   group: reg, tier (1 top), size (0: as many as it gets -- a district), direct up (the first n of its table),
 *          direct down (the last n), the league-slot byte its clubs carry;
 *   home:  club -> its district (the 4. divisjon league of its area);
 *   map:   district -> its 3. divisjon group and its 2. divisjon group (where a club of the area plays);
 *   ties:  tcup reg, tie, the winner's tier, the loser's tier (fl26swiss's fl26_swiss_tcup_result);
 *   reserves: club -> its first team (NFF Kampreglement 2-7: never at its first team's tier or above it, never
 *          above the 2. divisjon when the first team is at the top two; down with its first team).
 * At New Year, once every league of the pyramid is closed: each club's tier for next season (the direct places,
 * then the ties, then the reserve rule), then its league -- the same one when it stays, else by its home
 * (a district: its own; a group: its area's, else the group with fewest clubs), the fixed-size tiers kept at
 * their size (an extra club goes up / down by its table). Every list written through set_clubs, the slot byte of
 * a moved club set to its new league's. A table not a whole season, or a tie not decided: nobody moves. */
#define RG_MAX 512   /* lab 27/11/2026: Colombia, Peru, Ecuador, Chile on top of Argentina's ~90 leagues (was 128) */
#define RH_MAX 8192
#define RM_MAX 512
#define RTI_MAX 256
#define RR_MAX 512
#define RCL_MAX 8192
typedef struct { uint16_t reg; uint8_t tier, size, up, down, slot; uint8_t flags; } rgrp_t;
/* lab 18/11/2026 (Brazil's Serie B/C/D): per-league flags (fl26_join_rflags) --
     RGF_HOME  every club placed by its home each season (the Serie C's regional groups from 2028), not stayers first
     RGF_EMPTY the league may have no clubs (the Serie C's second group in 2027): skipped, not "nobody moves"
     RGF_EXT   a league of the game's (the Serie B): not waited for at New Year, its list written as ours
   a league's direct down for one closing season (fl26_join_rdown: the Serie C sends 2 down in 2026/2027, 3 a group
   after); up=255: who goes up is fl26swiss's to say (fl26_swiss_promoted: the Serie D's knockout, the Serie C's
   quadrangulares); a reserve list (fl26_join_rpool) fills a fixed tier that is short with nothing below it */
#define RGF_HOME  1
#define RGF_EMPTY 2
#define RGF_EXT   4
#define RGF_SIZE  16   /* lab 21/11/2026 (Argentina, D12): the league's clubs count follows its list each season */
#define RGF_BACK  64   /* 02/12/2026 (Santa Fe, GUIA-SANTAFE-LIGAS SF4): a club of this league whose home is a league of a lower tier (its liga
                          of the Federacion Santafesina) goes back to it at New Year unless it goes up -- the Regional's Santa Fe places are
                          the leagues' champions of each year, not kept */
#define RGF_HOLD  32   /* lab 27/11/2026 (Chile's ANFA associations, D2/D3): a league that never plays -- a holding area of the pyramid below its last tier: the
                          clubs that go down from the last tier wait in it (list order: the oldest first) and a short tier above takes its first, so the
                          associations stay out of the world and a club that drops out comes back in some year as a new one */
#define RDN_MAX 32
static uint16_t g_rdn_reg[RDN_MAX], g_rdn_year[RDN_MAX]; static uint8_t g_rdn_down[RDN_MAX]; static int g_nrdn = 0;
#define RPOOL_MAX 64
static uint32_t g_rpool[RPOOL_MAX]; static int g_nrpool = 0;
static rgrp_t g_rg[RG_MAX]; static int g_nrg = 0;
static int rg_active(void) { return g_nrg > 0; }
static int g_rg_region[RG_MAX]; static int g_rg_region_ok = 0;
/* lab 21/11/2026: the game empties the table of a league of its own (the LPF, RGF_EXT) before our New Year pass (the
   first 2026 turn: "league 30: its table is not a whole season (0 rows, 30 listed)"), so its last whole table of the
   season is kept here while it plays; a smaller played sum (the Apertura/Clausura view of lhview) is not taken */
#define XS_MAX 8
typedef struct { uint16_t reg, year; uint32_t rows, sum; unsigned char row[48 * 20]; } xsnap_t;
static xsnap_t g_xs[XS_MAX]; static int g_nxs = 0;
/* lab 27/11/2026 (Colombia, GUIA-COLOMBIA-FL27.md): a season of two tournaments of the game (the Liga BetPlay: total 119 = 168 + 169).
   `jline fl26_join_rtotal <total> <half> <half>`: the whole season's table of <total> is the two halves' kept tables added (points, matches,
   goals), so the promedio (fl26_join_rprom2 119 ...) counts 38 matches; both halves are kept while they play, as an RGF_EXT league's */
static uint16_t g_tot_reg = 0, g_tot_a = 0, g_tot_b = 0;
__declspec(dllexport) int fl26_join_rtotal(const uint32_t* v, int n)
{
  g_tot_reg = g_tot_a = g_tot_b = 0;
  if (v && n >= 3) { g_tot_reg = (uint16_t)v[0]; g_tot_a = (uint16_t)v[1]; g_tot_b = (uint16_t)v[2]; }
  logf("regional pyramid: the whole season of %u is the sum of %u and %u", (unsigned)g_tot_reg, (unsigned)g_tot_a, (unsigned)g_tot_b);
  return g_tot_reg ? 1 : 0;
}
static void ext_snap_one(uint16_t id)
{
  unsigned char* t = ((ctable_fn)(uintptr_t)(g_base + CTABLE_RVA))(id);
  uint32_t rows = t ? *(const uint32_t*)(t + 0x3c0) : 0;
  const unsigned char* rec = find_record(id);
  if (!rec || rows < 2 || rows > CAL_MAXCLUBS) return;
  uint32_t l[CAL_MAXCLUBS];
  if (cal_list(id, l) != (int)rows) return;
  uint8_t pl[CAL_MAXCLUBS]; uint32_t sum = 0;
  for (uint32_t k = 0; k < rows; k++) { pl[k] = t[k * 20 + 0x0f]; sum += pl[k]; }
  if (!cal_whole(pl, (int)rows)) return;
  uint16_t year = *(const uint16_t*)(rec + 0x2fc);
  int s = -1;
  for (int i = 0; i < g_nxs; i++) if (g_xs[i].reg == id) s = i;
  if (s < 0) { if (g_nxs >= XS_MAX) return; s = g_nxs++; g_xs[s].reg = id; g_xs[s].year = 0; g_xs[s].sum = 0; }
  xsnap_t* x = &g_xs[s];
  if (x->year == year && sum <= x->sum) return;
  memcpy(x->row, t, (size_t)rows * 20); x->rows = rows; x->year = year; x->sum = sum;
  logf("regional pyramid: table of %u kept (%u rows, %u played, season %u)", id, rows, sum, year);
}
static void ext_snap(void)
{
  if (!g_base) return;
  for (int g = 0; g < g_nrg; g++)
    if (g_rg[g].flags & RGF_EXT) ext_snap_one(g_rg[g].reg);
  if (g_tot_reg) { ext_snap_one(g_tot_a); ext_snap_one(g_tot_b); }
}
static unsigned char g_totbuf[48 * 20];
/* the whole season of the total: the two halves' kept tables of that season added; 0 when one is missing */
static int tot_rows(int season, uint32_t* rows)
{
  const xsnap_t *a = 0, *b = 0;
  for (int i = 0; i < g_nxs; i++) {
    if ((int)g_xs[i].year != season) continue;
    if (g_xs[i].reg == g_tot_a) a = &g_xs[i];
    if (g_xs[i].reg == g_tot_b) b = &g_xs[i];
  }
  if (!a || !b || a->rows > 48) return 0;
  uint32_t n = a->rows;
  memcpy(g_totbuf, a->row, (size_t)n * 20);
  for (uint32_t k = 0; k < n; k++) {
    unsigned char* r = g_totbuf + k * 20;
    uint32_t cl = *(const uint32_t*)r;
    uint64_t v = 0; for (int q = 0; q < 6; q++) v |= (uint64_t)r[9 + q] << (8 * q);
    int f = (int)((v >> 24) & 0xfff), ag = (int)((v >> 36) & 0xfff), pts = r[8], pj = r[0x0f];
    for (uint32_t j = 0; j < b->rows; j++) {
      const unsigned char* q2 = b->row + j * 20;
      if ((*(const uint32_t*)q2 >> 14) != (cl >> 14)) continue;
      uint64_t w = 0; for (int q = 0; q < 6; q++) w |= (uint64_t)q2[9 + q] << (8 * q);
      f += (int)((w >> 24) & 0xfff); ag += (int)((w >> 36) & 0xfff); pts += q2[8]; pj += q2[0x0f];
    }
    v = ((uint64_t)(f & 0xfff) << 24) | ((uint64_t)(ag & 0xfff) << 36);
    for (int q = 0; q < 6; q++) r[9 + q] = (unsigned char)(v >> (8 * q));
    r[8] = (unsigned char)(pts > 255 ? 255 : pts); r[0x0f] = (unsigned char)(pj > 255 ? 255 : pj);
  }
  for (uint32_t i = 1; i < n; i++)               /* points, goal difference, goals scored */
    for (uint32_t j = i; j > 0; j--) {
      unsigned char *x = g_totbuf + j * 20, *y = g_totbuf + (j - 1) * 20; int gx, gy;
      uint64_t u = 0, w = 0; for (int q = 0; q < 6; q++) { u |= (uint64_t)x[9 + q] << (8 * q); w |= (uint64_t)y[9 + q] << (8 * q); }
      gx = (int)((u >> 24) & 0xfff) - (int)((u >> 36) & 0xfff); gy = (int)((w >> 24) & 0xfff) - (int)((w >> 36) & 0xfff);
      int better = x[8] != y[8] ? x[8] > y[8] : gx != gy ? gx > gy : ((u >> 24) & 0xfff) > ((w >> 24) & 0xfff);
      if (!better) break;
      unsigned char tmp[20]; memcpy(tmp, x, 20); memcpy(x, y, 20); memcpy(y, tmp, 20);
    }
  *rows = n;
  return 1;
}
/* the rows of a pyramid league for the New Year: its live table when whole, else (a league of the game's) the kept one
   of that season; *rows 0 when neither */
static const unsigned char* rg_rows(uint16_t id, int season, uint32_t* rows, int* kept)
{
  if (g_tot_reg && id == g_tot_reg) {   /* lab 27/11/2026: a season of two tournaments: the halves added (fl26_join_rtotal) */
    *kept = 0; *rows = 0;
    if (tot_rows(season, rows)) { *kept = 1; return g_totbuf; }
    return 0;
  }
  unsigned char* t = ((ctable_fn)(uintptr_t)(g_base + CTABLE_RVA))(id);
  uint32_t r = t ? *(const uint32_t*)(t + 0x3c0) : 0;
  *kept = 0;
  if (t && r >= 2 && r <= CAL_MAXCLUBS) {
    uint8_t pl[CAL_MAXCLUBS];
    for (uint32_t k = 0; k < r; k++) pl[k] = t[k * 20 + 0x0f];
    if (cal_whole(pl, (int)r)) { *rows = r; return t; }
  }
  for (int i = 0; i < g_nxs; i++)
    if (g_xs[i].reg == id && g_xs[i].year == season) { *rows = g_xs[i].rows; *kept = 1; return g_xs[i].row; }
  *rows = r;
  return t;
}
static uint32_t g_rh_club[RH_MAX]; static uint16_t g_rh_dist[RH_MAX]; static int g_nrh = 0;
static uint16_t g_rm_dist[RM_MAX], g_rm_g3[RM_MAX], g_rm_g2[RM_MAX]; static int g_nrm = 0;
static uint16_t g_rti_reg[RTI_MAX]; static uint8_t g_rti_tie[RTI_MAX], g_rti_win[RTI_MAX], g_rti_lose[RTI_MAX], g_rti_par[RTI_MAX]; static int g_nrti = 0;
static uint32_t g_rr_club[RR_MAX], g_rr_parent[RR_MAX]; static int g_nrr = 0;
static int g_rg_done = 0;
typedef int (*tcupres_fn)(uint32_t reg, uint32_t tie, uint32_t* win, uint32_t* lose);
/* lab 21/11/2026 (Argentina's Interior, D11): invitations -- `jline fl26_join_rinvite <tcup reg> <count> <tier> <season>
   ...`: at the New Year closing <season> (0: every one), the first <count> clubs of the cup by campaign
   (fl26swiss's fl26_swiss_tcup_rank) not already going up to <tier> or above go to <tier>: the best six of each
   region in the Regional 2026 not promoted, to the Interior 2027 */
/* LAB-PAR-PARITY 26/11/2026 (Paraguay, GUIA 4.1): `jline fl26_join_rparity <n> (<league> <up in even closing years> <up in odd>)[n]`;
   `jline fl26_join_rkept <n> (<dest league> <cup reg> <idx> <parity 0/1/2> <k> <leagues to leave x k>)[n]`: at a New Year of that parity the
   club the cup kept (fl26swiss keep, idx 1...) joins the dest league's tier and leaves those leagues' lists (the Interligas champion, a
   selection that was a club of a league of no season, to the Intermedia a year after the final) */
#define RPAR_MAX 8
static uint16_t g_rpar_reg[RPAR_MAX]; static uint8_t g_rpar_even[RPAR_MAX], g_rpar_odd[RPAR_MAX]; static int g_nrpar = 0;
__declspec(dllexport) int fl26_join_rparity(const uint32_t* v, int n)
{
  g_nrpar = 0;
  if (!v || n < 1) return 0;
  for (int i = 0; i < (int)v[0] && 1 + 3 * i + 2 < n && g_nrpar < RPAR_MAX; i++) {
    g_rpar_reg[g_nrpar] = (uint16_t)v[1 + 3 * i]; g_rpar_even[g_nrpar] = (uint8_t)v[2 + 3 * i]; g_rpar_odd[g_nrpar] = (uint8_t)v[3 + 3 * i]; g_nrpar++;
  }
  logf("regional pyramid: %d up-by-parity rule(s)", g_nrpar);
  return g_nrpar;
}
#define RKEPT_MAX 8
#define RKEPT_EX 4
static uint16_t g_rk_dest[RKEPT_MAX], g_rk_cup[RKEPT_MAX], g_rk_ex[RKEPT_MAX][RKEPT_EX]; static uint8_t g_rk_idx[RKEPT_MAX], g_rk_par[RKEPT_MAX], g_rk_nex[RKEPT_MAX]; static int g_nrk = 0;
__declspec(dllexport) int fl26_join_rkept(const uint32_t* v, int n)
{
  g_nrk = 0;
  int p = 1;
  for (int i = 0; v && n >= 1 && i < (int)v[0] && p + 4 < n && g_nrk < RKEPT_MAX; i++) {
    int k = (int)v[p + 4];
    if (k < 0 || k > RKEPT_EX || p + 5 + k > n) break;
    g_rk_dest[g_nrk] = (uint16_t)v[p]; g_rk_cup[g_nrk] = (uint16_t)v[p + 1]; g_rk_idx[g_nrk] = (uint8_t)v[p + 2]; g_rk_par[g_nrk] = (uint8_t)v[p + 3]; g_rk_nex[g_nrk] = (uint8_t)k;
    for (int j = 0; j < k; j++) g_rk_ex[g_nrk][j] = (uint16_t)v[p + 5 + j];
    g_nrk++; p += 5 + k;
  }
  logf("regional pyramid: %d kept-club rule(s)", g_nrk);
  return g_nrk;
}
/* 28/11/2026 (Paraguay, the Interligas): `jline fl26_join_rmap <n> (<selection team id> <club team id>)[n]` -- the club a cup kept is the selection of a
   league; what goes up is the league's club (a team of its own, in a league of no season until then), the selection stays in the Interligas. */
#define RMAP_MAX 96
static uint32_t g_rmap_from[RMAP_MAX], g_rmap_to[RMAP_MAX]; static int g_nrmap = 0;
__declspec(dllexport) int fl26_join_rmap(const uint32_t* v, int n)
{
  g_nrmap = 0;
  for (int i = 0; v && n >= 1 && i < (int)v[0] && 2 + 2 * i < n && g_nrmap < RMAP_MAX; i++) {
    g_rmap_from[g_nrmap] = v[1 + 2 * i]; g_rmap_to[g_nrmap] = v[2 + 2 * i]; g_nrmap++;
  }
  logf("regional pyramid: %d selection -> club mapping(s)", g_nrmap);
  return g_nrmap;
}
/* 29/11/2026 (Paraguay, GUIA 7.2): `jline fl26_join_rcap <n> (<max> <tier> <k> <leagues x k>)[n]` -- leagues whose clubs together are at
   most <max> at New Year. The B Nacional relegates nobody and grew 14 -> 16 at the 2027->2028 turn (the Interligas' runner-up and an
   Intermedia club in, nobody out): the worst placed of the clubs staying in it leave, like a club of the interior that does not enrol again
   (the arrivals of this New Year never). `jline fl26_join_rcapout <n> (<team id> <league>)[n]`: where such a club goes -- a league's club
   back to its "Clubes de las Ligas" list (a league of no season, out of the pyramid), from where its selection may send it up again; a
   club with none goes to tier <tier> of the pyramid (the Pre Copa). */
#define RCAP_MAX 4
#define RCAP_K 8
static uint16_t g_rcap_reg[RCAP_MAX][RCAP_K]; static uint8_t g_rcap_k[RCAP_MAX], g_rcap_max[RCAP_MAX], g_rcap_tier[RCAP_MAX]; static int g_nrcap = 0;
__declspec(dllexport) int fl26_join_rcap(const uint32_t* v, int n)
{
  g_nrcap = 0;
  int p = 1;
  for (int i = 0; v && n >= 1 && i < (int)v[0] && p + 2 < n && g_nrcap < RCAP_MAX; i++) {
    int k = (int)v[p + 2];
    if (k < 1 || k > RCAP_K || p + 3 + k > n) break;
    g_rcap_max[g_nrcap] = (uint8_t)v[p]; g_rcap_tier[g_nrcap] = (uint8_t)v[p + 1]; g_rcap_k[g_nrcap] = (uint8_t)k;
    for (int j = 0; j < k; j++) g_rcap_reg[g_nrcap][j] = (uint16_t)v[p + 3 + j];
    g_nrcap++; p += 3 + k;
  }
  logf("regional pyramid: %d league set(s) with a most clubs", g_nrcap);
  return g_nrcap;
}
#define RCAPOUT_MAX 128
static uint32_t g_rco_team[RCAPOUT_MAX]; static uint16_t g_rco_reg[RCAPOUT_MAX]; static int g_nrco = 0;
__declspec(dllexport) int fl26_join_rcapout(const uint32_t* v, int n)
{
  g_nrco = 0;
  for (int i = 0; v && n >= 1 && i < (int)v[0] && 2 + 2 * i < n && g_nrco < RCAPOUT_MAX; i++) {
    g_rco_team[g_nrco] = v[1 + 2 * i]; g_rco_reg[g_nrco] = (uint16_t)v[2 + 2 * i]; g_nrco++;
  }
  logf("regional pyramid: %d club(s) with a league to go back to when a league over its most leaves them out", g_nrco);
  return g_nrco;
}
#define RINV_MAX 64
static uint16_t g_rinv_reg[RINV_MAX], g_rinv_season[RINV_MAX]; static uint8_t g_rinv_n[RINV_MAX], g_rinv_tier[RINV_MAX];
static int g_nrinv = 0;
typedef int (*tcuprank_fn)(uint32_t reg, uint32_t* out, int cap);
/* lab 21/11/2026 (the Federal A's Reválida): `jline fl26_join_rlast <league> <n> <tier> <from season> <to season> ...` --
   the last n of a league's table (a phase league out of the pyramid's groups: its clubs are of the Federal A's zones)
   go to <tier>, at the New Years closing seasons from..to (0: open) */
#define RLAST_MAX 32
static uint16_t g_rl_reg[RLAST_MAX], g_rl_from[RLAST_MAX], g_rl_to[RLAST_MAX]; static uint8_t g_rl_n[RLAST_MAX], g_rl_tier[RLAST_MAX];
static int g_nrl = 0;
/* lab 21/11/2026 (the Interior, GUIA 3.6): `jline fl26_join_rlasth <league> <n> <tier> <from> <to> <k> <homes x k> ...` --
   among the clubs of a league whose home (rhome) is one of the k homes (the Regional zones of one region), the last n
   of its table go to <tier>: the two worst of each region of a zone of two regions */
#define RLH_MAX 16
#define RLH_HOMES 40   /* 02/12/2026: the Litoral Sur's 7 zones and the 19 Santa Fe leagues (was 16) */
static uint16_t g_rlh_reg[RLH_MAX], g_rlh_from[RLH_MAX], g_rlh_to[RLH_MAX], g_rlh_home[RLH_MAX][RLH_HOMES];
static uint8_t g_rlh_n[RLH_MAX], g_rlh_tier[RLH_MAX], g_rlh_k[RLH_MAX]; static int g_nrlh = 0;
__declspec(dllexport) int fl26_join_rlasth(const uint32_t* v, int n)
{
  g_nrlh = 0;
  for (int i = 0; v && i + 5 < n && g_nrlh < RLH_MAX; ) {
    int k = (int)v[i + 5];
    if (k < 1 || k > RLH_HOMES || i + 6 + k > n) { logf("regional pyramid: rlasth -- bad line at value %d", i); break; }
    g_rlh_reg[g_nrlh] = (uint16_t)v[i]; g_rlh_n[g_nrlh] = (uint8_t)v[i + 1]; g_rlh_tier[g_nrlh] = (uint8_t)v[i + 2];
    g_rlh_from[g_nrlh] = (uint16_t)v[i + 3]; g_rlh_to[g_nrlh] = (uint16_t)v[i + 4]; g_rlh_k[g_nrlh] = (uint8_t)k;
    for (int j = 0; j < k; j++) g_rlh_home[g_nrlh][j] = (uint16_t)v[i + 6 + j];
    g_nrlh++; i += 6 + k;
  }
  logf("regional pyramid: %d relegation-by-region rule(s)", g_nrlh);
  return g_nrlh;
}
/* lab 21/11/2026 (the LPF, GUIA 3.1): relegation by promedio -- points over matches of the last three seasons in the
   league (a club promoted since: its own seasons only). `jline fl26_join_rprom <league> <tier> <n> (<team> <year> <points>
   <matches>)[n]`: the seasons before the career (2024, 2025: the source's table). Each New Year the season just closed
   is added from the league's table and kept in fl26join-promedios.txt next to the module (year team points matches; a
   season written again replaces itself, so a save loaded and played again stays right), and the worst promedio of the
   league not already going down goes to <tier> -- with the league's own last place (its group's `down` 1), two. */
#define PROM_MAX 400
typedef struct { uint32_t club; uint16_t year, pts, pj; } prom_t;
static prom_t g_prom[PROM_MAX]; static int g_nprom = 0; static uint16_t g_prom_reg = 0; static uint8_t g_prom_tier = 0;
static void prom_put(uint32_t club, int year, int pts, int pj)
{
  for (int i = 0; i < g_nprom; i++)
    if ((g_prom[i].club >> 14) == (club >> 14) && g_prom[i].year == year) { g_prom[i].pts = (uint16_t)pts; g_prom[i].pj = (uint16_t)pj; return; }
  if (g_nprom < PROM_MAX) { g_prom[g_nprom].club = club; g_prom[g_nprom].year = (uint16_t)year; g_prom[g_nprom].pts = (uint16_t)pts; g_prom[g_nprom].pj = (uint16_t)pj; g_nprom++; }
}
static void prom_path(char* out, size_t cap)
{
  HMODULE h = GetModuleHandleA("fl26join.dll");
  char d[MAX_PATH] = { 0 };
  if (!h || !GetModuleFileNameA(h, d, sizeof d)) { snprintf(out, cap, "fl26join-promedios.txt"); return; }
  char* sl = strrchr(d, 92); if (sl) sl[1] = 0;
  snprintf(out, cap, "%sfl26join-promedios.txt", d);
}
__declspec(dllexport) int fl26_join_rprom(const uint32_t* v, int n)
{
  g_nprom = 0;
  if (!v || n < 3) return 0;
  g_prom_reg = (uint16_t)v[0]; g_prom_tier = (uint8_t)v[1];
  int k = (int)v[2];
  for (int i = 0; i < k && 3 + 4 * i + 3 < n; i++) prom_put(v[3 + 4 * i] << 14, (int)v[4 + 4 * i], (int)v[5 + 4 * i], (int)v[6 + 4 * i]);
  char path[MAX_PATH]; prom_path(path, sizeof path);
  FILE* f = fopen(path, "r"); int fromfile = 0;
  if (f) {
    unsigned y, t, p2, j;
    while (fscanf(f, "%u %u %u %u", &y, &t, &p2, &j) == 4) { prom_put(t << 14, (int)y, (int)p2, (int)j); fromfile++; }
    fclose(f);
  }
  logf("regional pyramid: promedios of league %u -- %d season row(s) given, %d read from %s", g_prom_reg, k, fromfile, path);
  return g_nprom;
}
/* 03/12/2026 (the user: the promedios inside the game): the seasons kept for the promedio, for fl26swiss's Promedios page
   (prom_overlay) -- out[0] the league, out[1] the rows, then (team id, year, points, matches) per row: the world's
   seasons before the career and those the New Years added (fl26join-promedios.txt). -1: no promedio in this world */
__declspec(dllexport) int fl26_join_prom_rows(uint32_t* out, int cap)
{
  if (!g_prom_reg || !out || cap < 2) return -1;
  int k = 0;
  for (int i = 0; i < g_nprom && 2 + 4 * k + 3 < cap; i++, k++) {
    out[2 + 4 * k] = g_prom[i].club >> 14; out[3 + 4 * k] = g_prom[i].year;
    out[4 + 4 * k] = g_prom[i].pts; out[5 + 4 * k] = g_prom[i].pj;
  }
  out[0] = g_prom_reg; out[1] = (uint32_t)k;
  return k;
}
__declspec(dllexport) int fl26_join_rlast(const uint32_t* v, int n)
{
  g_nrl = 0;
  for (int i = 0; v && i + 4 < n && g_nrl < RLAST_MAX; i += 5) {
    g_rl_reg[g_nrl] = (uint16_t)v[i]; g_rl_n[g_nrl] = (uint8_t)v[i + 1]; g_rl_tier[g_nrl] = (uint8_t)v[i + 2];
    g_rl_from[g_nrl] = (uint16_t)v[i + 3]; g_rl_to[g_nrl] = (uint16_t)v[i + 4]; g_nrl++;
  }
  logf("regional pyramid: %d phase relegation rule(s)", g_nrl);
  return g_nrl;
}
/* lab 27/11/2026 (Ecuador's Serie B hexagonal of access): `jline fl26_join_rfirst <league> <n> <tier> <from season> <to season> ...` -- the first n of a
   (phase) league's table go to <tier>, at the New Years closing seasons from..to (0: open), as rlast's last n go down; a club already at or above the
   tier is passed over, and a reserve its first team's tier would not allow goes back down (the tier then takes the next of the table below) */
#define RFIRST_MAX 16
static uint16_t g_rf_reg[RFIRST_MAX], g_rf_from[RFIRST_MAX], g_rf_to[RFIRST_MAX]; static uint8_t g_rf_n[RFIRST_MAX], g_rf_tier[RFIRST_MAX];
static int g_nrf = 0;
__declspec(dllexport) int fl26_join_rfirst(const uint32_t* v, int n)
{
  g_nrf = 0;
  for (int i = 0; v && i + 4 < n && g_nrf < RFIRST_MAX; i += 5) {
    g_rf_reg[g_nrf] = (uint16_t)v[i]; g_rf_n[g_nrf] = (uint8_t)v[i + 1]; g_rf_tier[g_nrf] = (uint8_t)v[i + 2];
    g_rf_from[g_nrf] = (uint16_t)v[i + 3]; g_rf_to[g_nrf] = (uint16_t)v[i + 4]; g_nrf++;
  }
  logf("regional pyramid: %d phase promotion rule(s)", g_nrf);
  return g_nrf;
}
/* lab 24/11/2026 (Peru): `jline fl26_join_rfill <tier> <tcup reg> ...` -- a fixed-size tier that is short is filled first from
   the cup's campaign order (fl26swiss's fl26_swiss_tcup_rank): its clubs of the tier below that stay there, a reserve not
   above its first team's limit */
#define RFILL_MAX 8
static uint16_t g_rfill_reg[RFILL_MAX]; static uint8_t g_rfill_tier[RFILL_MAX]; static int g_nrfill = 0;
__declspec(dllexport) int fl26_join_rfill(const uint32_t* v, int n)
{
  g_nrfill = 0;
  for (int i = 0; v && i + 1 < n && g_nrfill < RFILL_MAX; i += 2) { g_rfill_tier[g_nrfill] = (uint8_t)v[i]; g_rfill_reg[g_nrfill] = (uint16_t)v[i + 1]; g_nrfill++; }
  logf("regional pyramid: %d fill-by-cup rule(s)", g_nrfill);
  return g_nrfill;
}
__declspec(dllexport) int fl26_join_rinvite(const uint32_t* v, int n)
{
  g_nrinv = 0;
  for (int i = 0; v && i + 3 < n && g_nrinv < RINV_MAX; i += 4) {
    g_rinv_reg[g_nrinv] = (uint16_t)v[i]; g_rinv_n[g_nrinv] = (uint8_t)v[i + 1];
    g_rinv_tier[g_nrinv] = (uint8_t)v[i + 2]; g_rinv_season[g_nrinv] = (uint16_t)v[i + 3]; g_nrinv++;
  }
  logf("regional pyramid: %d invitation rule(s)", g_nrinv);
  return g_nrinv;
}

/* ==== LAB-URU-PROM 25/11/2026 (Uruguay: reg. del Campeonato Uruguayo 2021, Anexo art. 8; GUIA-URUGUAI-FL27.md 3.1, U8):
 * relegation by promedio in several leagues -- points over the "ordinary" matches (the league's table: finals and
 * tie-breaks are other competitions) of the last <seasons> seasons IN THAT LEAGUE (a club promoted since: its seasons there
 * only), exact to the thousandth; the <ndown> worst go to <tier>.
 *   jline fl26_join_rprom2 <league> <tier> <seasons> <ndown> <tie cup reg or 0> <k> (<team> <year> <points> <matches> <gd>)[k]
 * (one line a league; a league given again replaces its rule). The seasons before the career come in the line; each New Year
 * the season just closed is added from the league's table and kept in fl26join-promedios2.txt (reg year team pts pj gd).
 * Level promedios across the line between the safe and the relegated (U8, art. 8 I-IV): the clubs of the level group are
 * ordered by art. 62 (here: the goal difference per match of the period, then the goals [adaptacao]); the last safe and
 * the first relegated of that order play the tie-break -- fl26swiss's cup <tie cup reg> asks fl26_join_prom_pair for its
 * sides in December; at the New Year its winner stays and its loser goes down (no result: the order decides). */
#define PR2_MAX 8
#define PR2_ROWS 3000
typedef struct { uint16_t reg; uint8_t tier, seasons, ndown; uint16_t cup; } pr2_t;
typedef struct { uint16_t reg, year; uint32_t club; uint16_t pts, pj; int16_t gd; } pr2row_t;
static pr2_t g_pr2[PR2_MAX]; static int g_npr2 = 0;
static pr2row_t g_pr2r[PR2_ROWS]; static int g_npr2r = 0; static int g_pr2_read = 0;
static void pr2_put(uint16_t reg, uint32_t club, int year, int pts, int pj, int gd)
{
  for (int i = 0; i < g_npr2r; i++)
    if (g_pr2r[i].reg == reg && (g_pr2r[i].club >> 14) == (club >> 14) && g_pr2r[i].year == year) {
      g_pr2r[i].pts = (uint16_t)pts; g_pr2r[i].pj = (uint16_t)pj; g_pr2r[i].gd = (int16_t)gd; return;
    }
  if (g_npr2r < PR2_ROWS) { pr2row_t* r = &g_pr2r[g_npr2r++]; r->reg = reg; r->club = club; r->year = (uint16_t)year; r->pts = (uint16_t)pts; r->pj = (uint16_t)pj; r->gd = (int16_t)gd; }
}
static void pr2_path(char* out, size_t cap)
{
  HMODULE h = GetModuleHandleA("fl26join.dll");
  char d[MAX_PATH] = { 0 };
  if (!h || !GetModuleFileNameA(h, d, sizeof d)) { snprintf(out, cap, "fl26join-promedios2.txt"); return; }
  char* sl = strrchr(d, 92); if (sl) sl[1] = 0;
  snprintf(out, cap, "%sfl26join-promedios2.txt", d);
}
static void pr2_read(void)
{
  if (g_pr2_read) return;
  g_pr2_read = 1;
  char path[MAX_PATH]; pr2_path(path, sizeof path);
  FILE* f = fopen(path, "r"); int k = 0;
  if (f) {
    unsigned rg, y, t, p2, j; int gd;
    while (fscanf(f, "%u %u %u %u %u %d", &rg, &y, &t, &p2, &j, &gd) == 6) { pr2_put((uint16_t)rg, t << 14, (int)y, (int)p2, (int)j, gd); k++; }
    fclose(f);
  }
  logf("regional pyramid: promedios (2) -- %d season row(s) read from %s", k, path);
}
static void pr2_write(void)
{
  char path[MAX_PATH]; pr2_path(path, sizeof path);
  FILE* f = fopen(path, "w");
  if (!f) return;
  for (int i = 0; i < g_npr2r; i++)
    if (g_pr2r[i].year >= 2026) fprintf(f, "%u %u %u %u %u %d\n", g_pr2r[i].reg, g_pr2r[i].year, g_pr2r[i].club >> 14, g_pr2r[i].pts, g_pr2r[i].pj, g_pr2r[i].gd);
  fclose(f);
}
__declspec(dllexport) int fl26_join_rprom2(const uint32_t* v, int n)
{
  if (!v || n < 6) return g_npr2;
  pr2_read();
  int at = -1;
  for (int i = 0; i < g_npr2; i++) if (g_pr2[i].reg == (uint16_t)v[0]) at = i;
  if (at < 0) { if (g_npr2 >= PR2_MAX) return g_npr2; at = g_npr2++; }
  pr2_t* p = &g_pr2[at];
  p->reg = (uint16_t)v[0]; p->tier = (uint8_t)v[1]; p->seasons = (uint8_t)v[2]; p->ndown = (uint8_t)v[3]; p->cup = (uint16_t)v[4];
  int k = (int)v[5];
  for (int i = 0; i < k && 6 + 5 * i + 4 < n; i++)
    pr2_put(p->reg, v[6 + 5 * i] << 14, (int)v[7 + 5 * i], (int)v[8 + 5 * i], (int)v[9 + 5 * i], (int)(int32_t)v[10 + 5 * i]);
  logf("regional pyramid: promedio of league %u -- %u season(s), %u down to tier %u, tie-break cup %u; %d row(s) given",
       p->reg, p->seasons, p->ndown, p->tier, p->cup, k);
  return g_npr2;
}
static void pr2_row_gd(const unsigned char* row, int* gd)
{
  uint64_t v = 0;
  for (int b = 0; b < 6; b++) v |= (uint64_t)row[9 + b] << (8 * b);
  *gd = (int)((v >> 24) & 0xfff) - (int)((v >> 36) & 0xfff);
}
typedef struct { uint32_t club; int sp, sj, sg; long key; } pr2c_t;   /* key: promedio x 1000 (exact to the thousandth) */
/* the order of league p's clubs by promedio this season (the table's rows as this season's), worst LAST */
static int pr2_order(const pr2_t* p, const unsigned char* t, uint32_t rows, int season, pr2c_t* o)
{
  int m = 0;
  for (uint32_t r = 0; r < rows && m < CAL_MAXCLUBS; r++) {
    const unsigned char* row = t + r * 20;
    uint32_t cl = *(const uint32_t*)row; int gd; pr2_row_gd(row, &gd);
    pr2c_t* x = &o[m++]; x->club = cl; x->sp = row[8]; x->sj = row[0x0f]; x->sg = gd;
    for (int q = 0; q < g_npr2r; q++) {
      const pr2row_t* h = &g_pr2r[q];
      if (h->reg != p->reg || (h->club >> 14) != (cl >> 14) || h->year >= season || h->year + p->seasons <= season) continue;
      x->sp += h->pts; x->sj += h->pj; x->sg += h->gd;
    }
    x->key = x->sj ? (long)((x->sp * 1000L) / x->sj) : 9000L;
  }
  for (int i = 1; i < m; i++)   /* best first: promedio, then the goal difference per match, then the goals [adaptacao] */
    for (int j = i; j > 0; j--) {
      pr2c_t *a = &o[j - 1], *b = &o[j];
      double ga = a->sj ? (double)a->sg / a->sj : 0, gb = b->sj ? (double)b->sg / b->sj : 0;
      if (b->key > a->key || (b->key == a->key && gb > ga)) { pr2c_t t2 = *a; *a = *b; *b = t2; } else break;
    }
  return m;
}
/* the tie-break's sides now (fl26swiss asks in December): slot 0 the last safe, 1 the first relegated, when their promedios
   are level; 0 none */
__declspec(dllexport) uint32_t fl26_join_prom_pair(uint32_t reg, uint32_t slot)
{
  pr2_read();
  for (int i = 0; i < g_npr2; i++) {
    const pr2_t* p = &g_pr2[i];
    if (p->reg != (uint16_t)reg) continue;
    uint32_t rows = 0; int kept = 0;
    HMODULE sw0 = GetModuleHandleA("fl26swiss.dll");
    typedef int (*syr_fn)(void);
    syr_fn syr = sw0 ? (syr_fn)(void*)GetProcAddress(sw0, "fl26_swiss_season_year") : 0;
    int season = syr ? syr() : -1;
    const unsigned char* t = rg_rows(p->reg, season, &rows, &kept);
    if (!t || rows < 4 || rows > CAL_MAXCLUBS || p->ndown >= rows) return 0;
    pr2c_t o[CAL_MAXCLUBS]; int m = pr2_order(p, t, rows, season, o);
    int safe = m - p->ndown;                  /* o[safe - 1] the last safe, o[safe] the first relegated */
    if (safe < 1 || o[safe - 1].key != o[safe].key) return 0;
    uint32_t a = o[safe - 1].club, b = o[safe].club;
    double ga = o[safe - 1].sj ? (double)o[safe - 1].sg / o[safe - 1].sj : 0, gb = o[safe].sj ? (double)o[safe].sg / o[safe].sj : 0;
    if (gb > ga) { uint32_t x = a; a = b; b = x; }   /* the better goal difference per match first: the 2nd leg at home */
    return slot == 0 ? a : slot == 1 ? b : 0;
  }
  return 0;
}
/* LAB-PAR-PLACES 26/11/2026: 1 when the club is among the <ndown> worst of league <reg>'s promedio now (the places of the Libertadores and
   the Sudamericana: "club rebaixado nao vai"); fl26swiss asks. A level promedio at the line: the order decides */
__declspec(dllexport) int fl26_join_prom_down(uint32_t reg, uint32_t club)
{
  pr2_read();
  for (int i = 0; i < g_npr2; i++) {
    const pr2_t* p = &g_pr2[i];
    if (p->reg != (uint16_t)reg) continue;
    uint32_t rows = 0; int kept = 0;
    HMODULE sw0 = GetModuleHandleA("fl26swiss.dll");
    typedef int (*syr_fn)(void);
    syr_fn syr = sw0 ? (syr_fn)(void*)GetProcAddress(sw0, "fl26_swiss_season_year") : 0;
    int season = syr ? syr() : -1;
    const unsigned char* t = rg_rows(p->reg, season, &rows, &kept);
    if (!t || rows < 4 || rows > CAL_MAXCLUBS || p->ndown >= rows) return 0;
    pr2c_t o[CAL_MAXCLUBS]; int m = pr2_order(p, t, rows, season, o);
    for (int k = m - p->ndown; k < m; k++) if (k >= 0 && (o[k].club >> 14) == (club >> 14)) return 1;
    return 0;
  }
  return 0;
}
/* ==== end of LAB-URU-PROM (part 1) ==== */
/* v: ng (reg tier size up down slot)[ng] nh (club dist)[nh] nm (dist g3 g2)[nm] nt (reg tie win lose)[nt]
      nr (club parent)[nr] */
__declspec(dllexport) int fl26_join_regional(const uint32_t* v, int n)
{
  g_rg_region_ok = 0;   /* the leagues are loaded again: their regions are read again */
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
    if (g_nrh < RH_MAX) { g_rh_club[g_nrh] = v[p] << 14; g_rh_dist[g_nrh] = (uint16_t)v[p + 1]; g_nrh++; }   /* a team id: its handle's upper bits */
  if (!TAKE(1)) return g_nrg;
  int nm = (int)v[p++];
  for (int i = 0; i < nm && TAKE(3); i++, p += 3)
    if (g_nrm < RM_MAX) { g_rm_dist[g_nrm] = (uint16_t)v[p]; g_rm_g3[g_nrm] = (uint16_t)v[p + 1]; g_rm_g2[g_nrm] = (uint16_t)v[p + 2]; g_nrm++; }
  if (!TAKE(1)) return g_nrg;
  int nt = (int)v[p++];
  for (int i = 0; i < nt && TAKE(4); i++, p += 4)
    if (g_nrti < RTI_MAX) { g_rti_reg[g_nrti] = (uint16_t)v[p]; g_rti_tie[g_nrti] = (uint8_t)v[p + 1];
                            g_rti_win[g_nrti] = (uint8_t)v[p + 2]; g_rti_lose[g_nrti] = (uint8_t)(v[p + 3] & 63); g_rti_par[g_nrti] = (uint8_t)((v[p + 3] >> 6) & 3); g_nrti++; }   /* LAB-PAR-PARITY: 1 even closing years, 2 odd */
  if (!TAKE(1)) return g_nrg;
  int nr = (int)v[p++];
  for (int i = 0; i < nr && TAKE(2); i++, p += 2)
    if (g_nrr < RR_MAX) { g_rr_club[g_nrr] = v[p] << 14; g_rr_parent[g_nrr] = v[p + 1] << 14; g_nrr++; }
#undef TAKE
  logf("regional pyramid: %d league(s), %d home(s), %d district map(s), %d tie rule(s), %d reserve side(s)",
       g_nrg, g_nrh, g_nrm, g_nrti, g_nrr);
  return g_nrg;
}

/* v: pairs (league reg, flags) */
__declspec(dllexport) int fl26_join_rflags(const uint32_t* v, int n)
{
  int k = 0;
  for (int i = 0; v && i + 1 < n; i += 2)
    for (int g = 0; g < g_nrg; g++) if (g_rg[g].reg == v[i]) { g_rg[g].flags = (uint8_t)v[i + 1]; k++; }
  logf("regional pyramid: flags on %d league(s)", k);
  return k;
}
/* v: triples (league reg, closing season's year, direct down) */
__declspec(dllexport) int fl26_join_rdown(const uint32_t* v, int n)
{
  g_nrdn = 0;
  for (int i = 0; v && i + 2 < n && g_nrdn < RDN_MAX; i += 3) {
    g_rdn_reg[g_nrdn] = (uint16_t)v[i]; g_rdn_year[g_nrdn] = (uint16_t)v[i + 1]; g_rdn_down[g_nrdn] = (uint8_t)v[i + 2]; g_nrdn++;
  }
  logf("regional pyramid: %d down rule(s) by season", g_nrdn);
  return g_nrdn;
}
/* v: team ids of the reserve list, in order */
__declspec(dllexport) int fl26_join_rpool(const uint32_t* v, int n)
{
  g_nrpool = 0;
  for (int i = 0; v && i < n && g_nrpool < RPOOL_MAX; i++) g_rpool[g_nrpool++] = v[i] << 14;
  logf("regional pyramid: a reserve list of %d club(s)", g_nrpool);
  return g_nrpool;
}
/* v: quads (league reg, first season, clubs, legs) -- from that season on the league is set to that size and
   that many meetings at New Year, after the lists are written (the Serie C: 24 once in 2027, two groups of 14
   home and away from 2028; the record's +0x30c low 7 bits, +0x308 bits 29-31, kept by the save) */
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
typedef struct { uint32_t club; int g, rank, tier, to, fresh; } rcl_t;   /* g: its league now; to: its league next; fresh: from the reserve list */
static int rg_of(uint16_t reg) { for (int i = 0; i < g_nrg; i++) if (g_rg[i].reg == reg) return i; return -1; }
static int rcl_find(const rcl_t* c, int n, uint32_t club)
{
  for (int i = 0; i < n; i++) if (cpo_same(c[i].club, club)) return i;
  return -1;
}
/* 25/12/2026: a phase's last places go down, but not a club that has gone up this New Year -- in a short zone a club can be among
   the last and still be in the knockouts that follow (the Federal A's Reválida: the 5th of five went up by the promotion, was
   sent down here, and the division above ended a club short). The next one above goes instead */
static int rcl_gone_up(const rcl_t* x, int place, uint32_t reg)
{
  if (x->tier >= g_rg[x->g].tier) return 0;
  logf("new year: regional -- %08x (place %d of %u) has gone up: passed over", x->club, place, (unsigned)reg);
  return 1;
}
/* LAB-URU-PROM (part 2) */
/* the New Year: each league's season kept, its ndown worst to their tier (the tie-break's loser among them) */
static void pr2_newyear(rcl_t* c, int n, int season, HMODULE sw)
{
  if (!g_npr2) return;
  typedef int (*tcupresy_fn)(uint32_t, uint32_t, uint32_t, uint32_t*, uint32_t*);
  tcupresy_fn resy = sw ? (tcupresy_fn)(void*)GetProcAddress(sw, "fl26_swiss_promser") : 0;   /* LAB-URU-PROMSER: the series by points */
  for (int i = 0; i < g_npr2; i++) {
    const pr2_t* p = &g_pr2[i];
    uint32_t rows = 0; int kept = 0;
    const unsigned char* t = rg_rows(p->reg, season, &rows, &kept);
    if (!t || rows < 4 || rows > CAL_MAXCLUBS) { logf("new year: regional -- promedio of %u: no table (%u rows)", p->reg, rows); continue; }
    pr2c_t o[CAL_MAXCLUBS]; int m = pr2_order(p, t, rows, season, o);
    int safe = m - p->ndown;
    if (safe >= 1 && safe < m && o[safe - 1].key == o[safe].key && p->cup && resy) {   /* the tie-break played */
      uint32_t w = 0, l = 0;
      if (((int (*)(uint32_t, uint32_t, uint32_t*, uint32_t*))(void*)resy)(p->cup, (uint32_t)season, &w, &l) && w && l) {
        int iw = -1, il = -1;
        for (int q = 0; q < m; q++) { if ((o[q].club >> 14) == (w >> 14)) iw = q; if ((o[q].club >> 14) == (l >> 14)) il = q; }
        if (iw >= 0 && il >= 0 && iw > il) { pr2c_t x = o[iw]; o[iw] = o[il]; o[il] = x; }
        logf("new year: regional -- promedio of %u: the tie-break won by %08x, lost by %08x", p->reg, w, l);
      }
    }
    for (uint32_t r = 0; r < rows; r++) {     /* the season just closed, kept */
      const unsigned char* row = t + r * 20; int gd; pr2_row_gd(row, &gd);
      pr2_put(p->reg, *(const uint32_t*)row, season, row[8], row[0x0f], gd);
    }
    pr2_write();
    for (int q = safe; q < m; q++) {
      int k = rcl_find(c, n, o[q].club);
      if (k < 0) continue;
      c[k].tier = p->tier;
      logf("new year: regional -- %08x down by promedio (%ld.%03ld, %d season(s) to %d)", o[q].club, o[q].key / 1000, o[q].key % 1000, p->seasons, season);
    }
  }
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
/* lab 24/11/2026 (Peru, GUIA-PERU-FL27.md 3.2/3.3: a reserve may play one tier below its first team, the Liga 2 under the
   Liga 1): the lowest tier number a reserve of a top-two first team may have -- Norway's 3 (default), Peru's 0 (none)
   `jline fl26_join_rrtop <tier>` */
static int g_rr_top2 = 3;
__declspec(dllexport) int fl26_join_rrtop(const uint32_t* v, int n)
{
  if (v && n >= 1) g_rr_top2 = (int)v[0];
  logf("regional pyramid: a reserve of a top-two first team plays tier %d or below", g_rr_top2);
  return g_rr_top2;
}
static int rg_region(int g);
/* the highest tier (smallest number) a reserve may play at, given its first team's tier next season; 0: no limit */
static int rr_top(const rcl_t* c, int n, uint32_t club)
{
  uint32_t par = rr_parent(club);
  if (!par) return 0;
  int j = rcl_find(c, n, par);
  if (j < 0) return 0;                          /* the first team plays outside the pyramid (none in Norway) */
  int pt = c[j].tier;
  int top = pt + 1;
  if (pt <= 2 && top < g_rr_top2) top = g_rr_top2;
  /* lab 09/12/2026 (CONMEBOL prueba 5): never below its own country's bottom tier. Peru's Liga 3 and Ecuador's Ascenso Nacional
     are the bottom now: a reserve whose first team went down to it had no tier below and went to a Colombian or an Argentine
     league (rg_pick's WARNING), and Peru lost a club each time. It stays at the bottom tier with its first team. */
  int me = rcl_find(c, n, club), R = me >= 0 ? rg_region(c[me].g) : -1, deep = 0;
  if (R >= 0) for (int g = 0; g < g_nrg; g++) if (g_rg[g].tier > deep && rg_region(g) == R) deep = g_rg[g].tier;
  if (deep && top > deep) top = deep;
  return top;
}
static int rg_count(const rcl_t* c, int n, int g) { int k = 0; for (int i = 0; i < n; i++) k += c[i].to == g; return k; }
/* lab 28/11/2026: the pyramids of several countries share this mover (Uruguay, Paraguay, Argentina, Peru...): a club that changes tier
   must stay in its own country's pyramid. The country is the league record's region (30 Uruguay, 31 Paraguay, 17 Argentina, 33 Peru...);
   -1 when the record is not found (then no restriction). Before, "the emptiest league of the tier" took the whole world: a Uruguayan
   Primera club fell into Paraguay's Intermedia and the Argentine B Metro's champion went up to it. */
static int rg_region(int g)
{
  if (!g_rg_region_ok) { for (int k = 0; k < RG_MAX; k++) g_rg_region[k] = -2; g_rg_region_ok = 1; }
  if (g < 0 || g >= RG_MAX) return -1;
  if (g_rg_region[g] == -2) { unsigned char* rc = (unsigned char*)find_record(g_rg[g].reg); if (!rc) return -1; g_rg_region[g] = rec_region(rc); }   /* not cached when the record is missing */
  return g_rg_region[g];
}
static int rg_same_pyramid(int a, int b) { int ra = rg_region(a), rb = rg_region(b); return ra < 0 || rb < 0 || ra == rb; }
/* the league of tier t for a club arriving there: its own (it stays), its home district (t 5) or its area's group */
static int rg_place(const rcl_t* c, int n, int i, int t)
{
  if (g_rg[c[i].g].tier == t && !(g_rg[c[i].g].flags & RGF_HOME) && !c[i].fresh) return c[i].g;
  uint16_t home = rh_home(c[i].club), want = 0;
  if (home) {   /* lab 18/11/2026: by the home league's tier (Norway: districts at 5; Brazil: the Serie D's groups) */
    int ht = -1;
    for (int g = 0; g < g_nrg; g++) if (g_rg[g].reg == home) ht = g_rg[g].tier;
    if (t == ht) want = home;
    else for (int m = 0; m < g_nrm; m++) if (g_rm_dist[m] == home) want = t == ht - 1 ? g_rm_g3[m] : t == ht - 2 ? g_rm_g2[m] : 0;
  }
  int best = -1, bestn = 1 << 30;
  if (!want && g_rg[c[i].g].tier == t - 1) {   /* lab 23/11/2026: one tier down without a home -- the leagues the maps put under
                                                   its own (a Federal A zone -> its regions' Interior zones; the B Metro -> the
                                                   C), the emptiest first. Before, the emptiest of the whole tier: a Federal A
                                                   club fell into the Primera C Zona B (74) and the Interior began 2028 short */
    uint16_t own = g_rg[c[i].g].reg;
    for (int g = 0; g < g_nrg; g++) {
      if (g_rg[g].tier != t) continue;
      int under = 0;
      for (int m = 0; m < g_nrm && !under; m++) under = g_rm_g2[m] == own && g_rm_g3[m] == g_rg[g].reg;
      if (!under || (g_rg[g].size && rg_count(c, n, g) >= g_rg[g].size)) continue;
      int k = rg_count(c, n, g);
      if (k < bestn) { bestn = k; best = g; }
    }
    if (best >= 0) return best;
  }
  for (int g = 0; g < g_nrg; g++) {
    if (g_rg[g].tier != t) continue;
    if (g_rg[g].reg == want && (!g_rg[g].size || rg_count(c, n, g) < g_rg[g].size)) return g;
    if (!rg_same_pyramid(c[i].g, g)) continue;               /* another country's league */
    int k = rg_count(c, n, g);
    if (k < bestn) { bestn = k; best = g; }
  }
  if (best < 0) {                                            /* nothing of its country at that tier: the old way (any league) */
    for (int g = 0; g < g_nrg; g++) {
      if (g_rg[g].tier != t) continue;
      int k = rg_count(c, n, g);
      if (k < bestn) { bestn = k; best = g; }
    }
    if (best >= 0) logf("new year: regional -- WARNING %08x (league %u, region %d) has no league of tier %d in its own region: goes to league %u (region %d)",
                        c[i].club, g_rg[c[i].g].reg, rg_region(c[i].g), t, g_rg[best].reg, rg_region(best));
  }
  return best;
}
/* lab 18/11/2026: the lists the mover wrote, kept for the door: in a region with leagues of the game's (Brazil) the
   game's own New Year pass rebuilds a league under one of its own (the Serie C under the Serie B) from its table
   after us -- 2028 started with the C's 24 of 2027 again. At the door (New Year, then day 41) the kept list is
   written once more when the league's differs. Kept in memory only: a save loaded in between has none. */
static uint32_t g_rgl_cl[RG_MAX][CAL_MAXCLUBS]; static int g_rgl_n[RG_MAX]; static int g_rgl_on = 0, g_rgl_season = -1;
/* lab 02/12/2026 (Argentina, the LPF in the 2027 format): a league of the game's in the pyramid (RGF_EXT, the LPF).
   in-game log of test 10: the season end after the New Year pass gave the LPF -- its table whole and final -- to the game's
   mover, which wrote its 2026 thirty back; the zones are put right at their door (rg_reapply), the LPF never was: the
   two relegated clubs played the LPF and their zone, the two promoted ones no league. in-game log of test 11: sent down the
   no-movement path instead, the LPF was not let into 2027 at all (no enter_season(30), its fixture "asked with 0
   clubs", the Copa's LPF sides 00000000) -- the game's own league goes on through the game's own mover. So the mover
   keeps it, and at its door, the step before enter_season, the pass's list is written again (rg_ext_door) -- only
   when the league holds exactly last season's clubs, the ones the mover puts back; and the slot bytes of the clubs
   that went in or out of it as the pass wrote them. The list before the pass and those slots are kept here; the
   pass sets g_rgl_pend, the next teardown clears it. */
static int g_rgl_pend = 0, g_rgl_quiet = 0;
static uint32_t g_rgl_prev[RG_MAX][CAL_MAXCLUBS]; static int g_rgl_nprev[RG_MAX];
#define RGL_XMV 32
static uint32_t g_rgl_xmv_club[RGL_XMV]; static uint8_t g_rgl_xmv_slot[RGL_XMV]; static int g_rgl_nxmv = 0;
static void rg_pass_new(void) { g_rgl_pend = 0; }
/* a league's shape for the season after `season` (fl26_join_rshape): set at New Year and again at the door, where the
   game's own pass has put the record's configured clubs and meetings back (the Serie C under the Serie B, 2028) */
static void rg_shape(int g, int season, const char* when)
{
  if ((g_rg[g].flags & RGF_SIZE) && g_rgl_n[g] >= 2) {   /* lab 21/11/2026: variable sizes (D12) */
    unsigned char* rc = (unsigned char*)find_record(g_rg[g].reg);
    if (rc) {
      uint32_t b = *(uint32_t*)(rc + 0x30c), nb = (b & ~0x7fu) | ((uint32_t)g_rgl_n[g] & 0x7f);
      if (nb != b) {
        *(uint32_t*)(rc + 0x30c) = nb;
        logf("%s: regional -- league %u set to %d clubs (its list; was %u)", when, g_rg[g].reg, g_rgl_n[g], (unsigned)(b & 0x7f));
      }
    }
  }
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
/* lab 03/12/2026 (in-game log of test 19): a league's new list. The Regional's zones emptied at the 2027 New Year (rzfit)
   kept their 2026 clubs: fl26chain's guard refuses an empty list for a league of ours that holds clubs ("guard:
   refused an empty club list", 108 times: 36 zones at the pass, the New Year door and day 41's) -- it was put there
   for the game's season-end pass, which emptied ours (2026-09-22). So those zones were let in on day 41 and played
   their 2026 clubs a second time. When an empty list of ours is refused, the record is emptied here exactly as
   set_clubs 0x141522b50 empties it (measured: 0x1414c9740 every one of the 48 slots of +0x170 the null handle
   0xffffffff and +0x308 bits 16-22 0; 0x1414ca020 the flag in +0x304 bit 8; 0x1414c97a0 the 48 slots of +0x234 and
   +0x30c bits 22-28) */
static void rg_set_list(uint16_t reg, uint32_t* lst, int m, const char* when)
{
  vec32_t va = { lst, lst + m, lst + CAL_MAXCLUBS };
  ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(reg, &va, 1);
  if (m > 0 || !ours(reg)) return;
  uint32_t now[CAL_MAXCLUBS]; int k = cal_list(reg, now);
  unsigned char* rec = (unsigned char*)find_record(reg);
  if (!rec || k <= 0) return;
  for (int i = 0; i < 48; i++) {
    *(uint32_t*)(rec + 0x170 + 4 * i) = 0xffffffffu;
    *(uint32_t*)(rec + 0x234 + 4 * i) = 0xffffffffu;
  }
  *(uint32_t*)(rec + 0x308) &= ~(0x7fu << 16);
  *(uint32_t*)(rec + 0x304) |= 1u << 8;
  *(uint32_t*)(rec + 0x30c) &= ~(0x7fu << 22);
  logf("%s: regional -- league %u: its empty list refused (it held %d club(s)); emptied in its record as set_clubs "
       "would (%d listed now)", when, reg, k, cal_list(reg, now));
}
/* lab 18/11/2026: the whole New Year list (the game's own leagues and ours on it): a league of ours in a region
   with leagues of the game's (Brazil) is closed with them, not "alone" */
static const uint16_t* g_rg_all = 0; static int g_rg_nall = 0;
static void rz_balance(rcl_t* c, int n, int season);
static void regional_exchange(const uint16_t* closed, int nclosed, unsigned char* blk, uint32_t mask)
{
  if (!g_nrg) return;
  for (int i = 0; i < g_nrg; i++) {
    int in = 0;
    if (g_rg[i].flags & RGF_EXT) continue;                   /* a league of the game's: not on our list */
    for (int j = 0; j < nclosed; j++) in |= closed[j] == g_rg[i].reg;
    for (int j = 0; j < g_rg_nall && g_rg_all; j++) in |= g_rg_all[j] == g_rg[i].reg;
    if (!in) {                                               /* every league of the pyramid at once */
      /* 30/11/2026: said -- the 2027->2028 turn of a reloaded career moved nobody and the log had no line why */
      static int said = 0;
      if (said++ < 20) logf("new year: regional -- not yet: league %u of the pyramid is not closed in this pass (%d closed)", g_rg[i].reg, nclosed);
      return;
    }
  }
  HMODULE sw0 = GetModuleHandleA("fl26swiss.dll");
  seasonyr_fn syr = sw0 ? (seasonyr_fn)(void*)GetProcAddress(sw0, "fl26_swiss_season_year") : 0;
  promoted_fn prom = sw0 ? (promoted_fn)(void*)GetProcAddress(sw0, "fl26_swiss_promoted") : 0;
  int season = syr ? syr() : -1;
  {   /* lab 18/11/2026: the season just closed is the leagues' own (+0x2fc): at New Year the calendar still reads the
         old year with the day back at 0, and fl26_swiss_season_year said 2026 for the 2027 season */
    int best = -1;
    for (int g = 0; g < g_nrg; g++) {
      if (g_rg[g].flags & RGF_EXT) continue;
      const unsigned char* r0 = find_record(g_rg[g].reg);
      int y = r0 ? *(const uint16_t*)(r0 + 0x2fc) : -1;
      if (y >= 1900 && y < 3000 && y > best) best = y;
    }
    if (best > 0) season = best;
  }
  /* lab 21/11/2026: once per season (the season just closed), not once per game session -- with the game left open,
     2027->2028 and 2028->2029 moved nobody (the flag of 2026->2027 still set) */
  if (g_rg_done && g_rg_done == (season > 0 ? season : 1)) {
    static int said2 = 0;
    if (said2++ < 6) logf("new year: regional -- season %d moved already in this session: nothing to do", season);
    return;
  }
  static rcl_t c[RCL_MAX]; int n = 0;
  /* 30/11/2026: a league whose table is not a whole season freezes its own country only (its region): every club of
     that country stays where it is, the other countries move. Before, it stopped the whole world (2029: Argentina's
     Primera Nacional, 19 clubs after a club went down and up in one turn, held Paraguay, Peru, Uruguay... still) */
  static uint8_t frz[RG_MAX]; int frz_reg[16], nfrz = 0;
  memset(frz, 0, sizeof frz);
  /* the clubs and their ranks: each league's table (a whole season), its list as the fallback order */
  for (int g = 0; g < g_nrg; g++) {
    uint32_t t[CAL_MAXCLUBS], l[CAL_MAXCLUBS]; uint8_t pl[CAL_MAXCLUBS];
    int r = cal_table(g_rg[g].reg, t, pl), m = cal_list(g_rg[g].reg, l);
    if (g_rg[g].flags & RGF_EXT) {
      uint32_t xr = 0; int kept = 0;
      const unsigned char* xt = rg_rows(g_rg[g].reg, season, &xr, &kept);
      if (kept) {
        r = (int)xr;
        for (int k = 0; k < r; k++) { t[k] = *(const uint32_t*)(xt + k * 20); pl[k] = xt[k * 20 + 0x0f]; }
        logf("new year: regional -- league %u: the game emptied its table, its kept table of %d is used (%d rows)", g_rg[g].reg, season, r);
      }
    }
    if ((m <= 0 || rg_all_pool(g_rg[g].reg)) && (g_rg[g].flags & RGF_EMPTY)) continue;
    if (g_rg[g].flags & RGF_HOLD) {      /* lab 27/11/2026: a holding league: its clubs are in the pyramid by list order, no table to wait for */
      for (int k = 0; k < m && n < RCL_MAX; k++) { c[n].club = l[k]; c[n].g = g; c[n].rank = k + 1; c[n].tier = g_rg[g].tier; c[n].to = -1; c[n].fresh = 0; n++; }
      continue;
    }
    if (rsleep_is(g_rg[g].reg)) { logf("new year: regional -- league %u asleep this season: its placeholders left out, it is filled", g_rg[g].reg); continue; }     /* lab 18/11/2026: the C's second group in 2027 (asleep, the reserve clubs) */
    if (m <= 0) { logf("new year: regional -- league %u has no clubs; left out (22/11: no longer stops the pyramid)", g_rg[g].reg); continue; }
    if (m == 1) {   /* lab 22/11/2026: a zone left with one club (the Regional's 190 in 2027) plays nobody -- it stays,
                       first; before, its table was never whole and the whole pyramid stood still */
      if (n < RCL_MAX) { c[n].club = l[0]; c[n].g = g; c[n].rank = 1; c[n].tier = g_rg[g].tier; c[n].to = -1; c[n].fresh = 0; n++; }
      logf("new year: regional -- league %u has one club (%08x): it stays, first", g_rg[g].reg, l[0]);
      continue;
    }
    if (r < m || !cal_whole(pl, r)) {
      int rgn = rg_region(g);
      logf("new year: regional -- league %u: its table is not a whole season (%d rows, %d listed); nobody moves in its country (region %d)", g_rg[g].reg, r, m, rgn);
      if (rgn < 0) return;                                   /* no region known: the old way, nobody anywhere */
      { int had = 0; for (int q = 0; q < nfrz; q++) had |= frz_reg[q] == rgn;   /* 02/12/2026: once per country -- the opening New Year of a career
                                                                                 (every table empty) filled the 16 with Uruguay's region 30 and
                                                                                 Argentina's 17 was never frozen: its clubs moved by list order */
        if (!had && nfrz < 16) frz_reg[nfrz++] = rgn; }
      for (int k = 0; k < m && n < RCL_MAX; k++)
        if (rcl_find(c, n, l[k]) < 0) { c[n].club = l[k]; c[n].g = g; c[n].rank = k + 1; c[n].tier = g_rg[g].tier; c[n].to = -1; c[n].fresh = 0; n++; }
      continue;
    }
    for (int k = 0; k < r && n < RCL_MAX; k++) {
      if (cpo_find(l, m, t[k]) < 0) continue;
      int d = rcl_find(c, n, t[k]);
      if (d >= 0) {   /* 30/11/2026: a club on two lists of the pyramid (2027: 02a7c098 in the LPF and the Primera Nacional): the
                         league of the game's kept it by mistake (see rg_reapply), so it is counted in ours */
        int theirs = (g_rg[c[d].g].flags & RGF_EXT) && !(g_rg[g].flags & RGF_EXT);
        logf("new year: regional -- %08x is listed in league %u (place %d) and in league %u (place %d): kept in %u only",
             t[k], g_rg[c[d].g].reg, c[d].rank, g_rg[g].reg, k + 1, theirs ? g_rg[g].reg : g_rg[c[d].g].reg);
        if (theirs) { c[d].g = g; c[d].rank = k + 1; c[d].tier = g_rg[g].tier; }
        continue;
      }
      c[n].club = t[k]; c[n].g = g; c[n].rank = k + 1; c[n].tier = g_rg[g].tier; c[n].to = -1; c[n].fresh = 0; n++;
    }
    /* lab 18/11/2026: a club on the list with no table row (put in by another exchange) stays, last */
    for (int k = 0, extra = 0; k < m && n < RCL_MAX; k++)
      if (cpo_find(t, r, l[k]) < 0 && rcl_find(c, n, l[k]) < 0) {
        c[n].club = l[k]; c[n].g = g; c[n].rank = r + 1 + extra++; c[n].tier = g_rg[g].tier; c[n].to = -1; c[n].fresh = 0; n++;
      }
  }
  for (int g = 0; g < g_nrg; g++)
    for (int q = 0; q < nfrz; q++) if (rg_region(g) == frz_reg[q]) frz[g] = 1;
  /* lab 21/11/2026: done only now -- the opening New Year of a new career (tables empty) returned above and
     used to mark it done, so the real one at the end of 2026 was skipped and nobody moved */
  g_rg_done = season > 0 ? season : 1;
  /* the direct places, by each league's eligible order (a reserve that may not go up is passed over) */
  for (int g = 0; g < g_nrg; g++) {
    int rows = 0; for (int i = 0; i < n; i++) rows += c[i].g == g;
    int down = g_rg[g].down;
    for (int k = 0; k < g_nrdn; k++) if (g_rdn_reg[k] == g_rg[g].reg && g_rdn_year[k] == season) down = g_rdn_down[k];
    for (int i = 0; i < n; i++) if (c[i].g == g && c[i].rank > rows - down) c[i].tier = g_rg[g].tier + 1;
    if (g_rg[g].up == 255) {                                 /* lab 18/11/2026: fl26swiss names who goes up */
      uint32_t up[8]; int nu = prom ? prom(g_rg[g].reg, up, 8) : 0;
      if (!nu) logf("new year: regional -- league %u: no promoted clubs from fl26swiss (season %d); nobody of it goes up", g_rg[g].reg, season);
      for (int u = 0; u < nu; u++) {
        int i = rcl_find(c, n, up[u]);
        if (i >= 0 && c[i].g == g) { c[i].tier = g_rg[g].tier - 1; logf("new year: regional -- %08x up from %u (fl26swiss)", c[i].club, g_rg[g].reg); }
      }
      continue;
    }
    int left = g_rg[g].up;
    for (int q = 0; q < g_nrpar; q++) if (g_rpar_reg[q] == g_rg[g].reg) left = (season & 1) ? g_rpar_odd[q] : g_rpar_even[q];   /* LAB-PAR-PARITY */
    for (int rank = 1; rank <= rows && left > 0; rank++)
      for (int i = 0; i < n; i++)
        if (c[i].g == g && c[i].rank == rank) {
          int top = rr_top(c, n, c[i].club);
          if (top && g_rg[g].tier - 1 < top) break;          /* a reserve may not go up: the next one */
          c[i].tier = g_rg[g].tier - 1; left--; break;
        }
  }
  /* the ties */
  HMODULE sw = GetModuleHandleA("fl26swiss.dll");
  tcupres_fn res = sw ? (tcupres_fn)(void*)GetProcAddress(sw, "fl26_swiss_tcup_result") : 0;
  typedef int (*tcupresy_fn)(uint32_t, uint32_t, uint32_t, uint32_t*, uint32_t*);   /* lab 22/11/2026: the closed season exactly */
  tcupresy_fn resy = sw ? (tcupresy_fn)(void*)GetProcAddress(sw, "fl26_swiss_tcup_result_y") : 0;
  for (int k = 0; k < g_nrti; k++) {
    uint32_t w = 0, l = 0;
    if (g_rti_par[k] && g_rti_par[k] != ((season & 1) ? 2 : 1)) continue;   /* LAB-PAR-PARITY */
    if (resy && season > 0 ? !resy(g_rti_reg[k], g_rti_tie[k], (uint32_t)season, &w, &l) : (!res || !res(g_rti_reg[k], g_rti_tie[k], &w, &l))) {
      logf("new year: regional -- tie %u/%u not decided (or no fl26swiss); its clubs keep their places", g_rti_reg[k], g_rti_tie[k]);
      continue;
    }
    int iw = rcl_find(c, n, w), il = rcl_find(c, n, l);
    if (iw >= 0 && g_rti_win[k]) c[iw].tier = g_rti_win[k];
    if (il >= 0 && g_rti_lose[k]) c[il].tier = g_rti_lose[k];
    logf("new year: regional -- tie %u/%u: %08x to tier %u, %08x to tier %u", g_rti_reg[k], g_rti_tie[k], w, g_rti_win[k], l, g_rti_lose[k]);
  }
  for (int k = 0; k < g_nrl; k++) {   /* lab 21/11/2026: a phase league's last places (fl26_join_rlast) */
    if ((g_rl_from[k] && season < g_rl_from[k]) || (g_rl_to[k] && season > g_rl_to[k])) continue;
    uint32_t t[CAL_MAXCLUBS]; uint8_t pl[CAL_MAXCLUBS];
    int r = cal_table(g_rl_reg[k], t, pl), took = 0;
    for (int j = r - 1; j >= 0 && took < g_rl_n[k]; j--) {
      int i = rcl_find(c, n, t[j]);
      if (i < 0) continue;
      if (g_rg[c[i].g].tier >= g_rl_tier[k]) {   /* lab 23/11/2026: not one of the phase's own (a Promocional club, tier 5) */
        logf("new year: regional -- %08x (place %d of %u) plays at tier %u already: passed over", c[i].club, j + 1, g_rl_reg[k], g_rg[c[i].g].tier);
        continue;
      }
      if (rcl_gone_up(&c[i], j + 1, g_rl_reg[k])) continue;
      c[i].tier = g_rl_tier[k]; took++;
      logf("new year: regional -- %08x (place %d of %u) to tier %u", c[i].club, j + 1, g_rl_reg[k], g_rl_tier[k]);
    }
    if (took < g_rl_n[k]) logf("new year: regional -- %u: %d of %u last place(s) found (%d rows)", g_rl_reg[k], took, g_rl_n[k], r);
  }
  for (int k = 0; k < g_nrf; k++) {   /* lab 27/11/2026: a phase league's first places (fl26_join_rfirst) */
    if ((g_rf_from[k] && season < g_rf_from[k]) || (g_rf_to[k] && season > g_rf_to[k])) continue;
    uint32_t t[CAL_MAXCLUBS]; uint8_t pl[CAL_MAXCLUBS];
    int r = cal_table(g_rf_reg[k], t, pl), took = 0;
    for (int j = 0; j < r && took < g_rf_n[k]; j++) {
      int i = rcl_find(c, n, t[j]);
      if (i < 0) continue;
      if (c[i].tier <= g_rf_tier[k]) continue;                  /* up already */
      int par = rr_top(c, n, c[i].club);                         /* a reserve may not go above its first team's tier */
      if (par && (int)g_rf_tier[k] < par) { logf("new year: regional -- %08x (place %d of %u) is a reserve: it stays", c[i].club, j + 1, g_rf_reg[k]); continue; }
      c[i].tier = g_rf_tier[k]; took++;
      logf("new year: regional -- %08x (place %d of %u) to tier %u", c[i].club, j + 1, g_rf_reg[k], g_rf_tier[k]);
    }
    if (took < g_rf_n[k]) logf("new year: regional -- %u: %d of %u first place(s) found (%d rows)", g_rf_reg[k], took, g_rf_n[k], r);
  }
  for (int k = 0; k < g_nrlh; k++) {   /* lab 21/11/2026: the last of each region inside a zone (fl26_join_rlasth) */
    if ((g_rlh_from[k] && season < g_rlh_from[k]) || (g_rlh_to[k] && season > g_rlh_to[k])) continue;
    uint32_t t[CAL_MAXCLUBS]; uint8_t pl[CAL_MAXCLUBS];
    int r = cal_table(g_rlh_reg[k], t, pl), took = 0;
    for (int j = r - 1; j >= 0 && took < g_rlh_n[k]; j--) {
      uint16_t h = rh_home(t[j]); int mine = 0;
      for (int q = 0; q < g_rlh_k[k] && !mine; q++) mine = h == g_rlh_home[k][q];
      int i = mine ? rcl_find(c, n, t[j]) : -1;
      if (i < 0) continue;
      if (rcl_gone_up(&c[i], j + 1, g_rlh_reg[k])) continue;
      c[i].tier = g_rlh_tier[k]; took++;
      logf("new year: regional -- %08x (place %d of %u, its region) to tier %u", c[i].club, j + 1, g_rlh_reg[k], g_rlh_tier[k]);
    }
  }
  pr2_newyear(c, n, season, sw);   /* LAB-URU-PROM */
  if (g_prom_reg) {   /* lab 21/11/2026: the promedio (fl26_join_rprom) */
    uint32_t rows = 0; int kept = 0;
    const unsigned char* t = rg_rows(g_prom_reg, season, &rows, &kept);
    if (t && rows >= 4 && rows <= CAL_MAXCLUBS) {
      for (uint32_t r = 0; r < rows; r++) prom_put(*(const uint32_t*)(t + r * 20), season, t[r * 20 + 8], t[r * 20 + 0x0f]);
      char path[MAX_PATH]; prom_path(path, sizeof path);
      FILE* f = fopen(path, "w");
      if (f) { for (int i = 0; i < g_nprom; i++) if (g_prom[i].year >= 2026) fprintf(f, "%u %u %u %u\n", g_prom[i].year, g_prom[i].club >> 14, g_prom[i].pts, g_prom[i].pj); fclose(f); }
      /* 03/12/2026 (the user): level promedios -- the worse placed of the annual table goes down (the rows are in the
         table's order, so the later of two level ones); compared exactly, points x matches, not in floating point. A club
         with no match in the league counts 9.000, as before */
      int worst = -1; int64_t wsp = 9, wsj = 1;
      for (uint32_t r = 0; r < rows; r++) {
        uint32_t cl = *(const uint32_t*)(t + r * 20);
        int i = rcl_find(c, n, cl);
        if (i < 0 || c[i].tier > g_prom_tier - 1) continue;          /* going down already (the last place) */
        int64_t sp = 0, sj = 0;
        for (int q = 0; q < g_nprom; q++)
          if ((g_prom[q].club >> 14) == (cl >> 14) && g_prom[q].year + 2 >= season && g_prom[q].year <= season) { sp += g_prom[q].pts; sj += g_prom[q].pj; }
        if (!sj) { sp = 9; sj = 1; }
        if (worst < 0 || sp * wsj <= wsp * sj) { wsp = sp; wsj = sj; worst = i; }
      }
      if (worst >= 0) {
        c[worst].tier = g_prom_tier;
        logf("new year: regional -- %08x down by promedio (%.3f, seasons %d-%d)", c[worst].club, (double)wsp / (double)wsj, season - 2, season);
      }
      /* and the last of the annual table not already down (2026: the promedio's last was the table's last too, so the
         table's penúltimo went down -- Wikipedia, "Tabla de descenso por promedio") */
      for (int r = (int)rows - 1; r >= 0; r--) {
        int i = rcl_find(c, n, *(const uint32_t*)(t + r * 20));
        if (i < 0 || c[i].tier >= g_prom_tier) continue;
        c[i].tier = g_prom_tier;
        logf("new year: regional -- %08x down as the annual table's last still up (place %d)", c[i].club, r + 1);
        break;
      }
    } else logf("new year: regional -- promedio of %u: no table (%u rows)", g_prom_reg, rows);
  }
  {   /* lab 21/11/2026: the invitations (fl26_join_rinvite) */
    tcuprank_fn rank = sw ? (tcuprank_fn)(void*)GetProcAddress(sw, "fl26_swiss_tcup_rank") : 0;
    for (int k = 0; k < g_nrinv; k++) {
      if (g_rinv_season[k] && g_rinv_season[k] != season) continue;
      uint32_t lst[256]; int m = rank ? rank(g_rinv_reg[k], lst, 256) : 0, took = 0;
      for (int j = 0; j < m && took < g_rinv_n[k]; j++) {
        int i = rcl_find(c, n, lst[j]);
        if (i < 0 || c[i].tier <= g_rinv_tier[k]) continue;        /* not of the pyramid, or going there (or up) already */
        c[i].tier = g_rinv_tier[k]; took++;
        logf("new year: regional -- %08x invited to tier %u (cup %u, campaign place %d)", c[i].club, g_rinv_tier[k], g_rinv_reg[k], j + 1);
      }
      if (took < g_rinv_n[k]) logf("new year: regional -- cup %u: %d of %u invitation(s) given (%d ranked)", g_rinv_reg[k], took, g_rinv_n[k], m);
    }
  }
  static uint32_t kept_club[RKEPT_MAX]; static int kept_to[RKEPT_MAX];
  for (int k = 0; k < g_nrk; k++) {   /* LAB-PAR-PARITY: the club a cup kept joins the dest league's tier */
    kept_club[k] = 0; kept_to[k] = -1;
    if (g_rk_par[k] && g_rk_par[k] != ((season & 1) ? 2 : 1)) continue;
    typedef uint32_t (*kept_fn)(uint32_t, uint32_t);
    kept_fn kf = sw ? (kept_fn)(void*)GetProcAddress(sw, "fl26_swiss_kept") : 0;
    uint32_t kc = kf ? kf(g_rk_cup[k], g_rk_idx[k]) : 0;
    if (kc) {   /* the league's club goes up, not its selection (fl26_join_rmap) */
      for (int q = 0; q < g_nrmap; q++)
        if (g_rmap_from[q] == (kc >> 14)) {
          logf("new year: regional -- kept by cup %u place %d: selection %u -> its club %u", g_rk_cup[k], g_rk_idx[k], g_rmap_from[q], g_rmap_to[q]);
          kc = g_rmap_to[q] << 14; break;
        }
    }
    int gd = rg_of(g_rk_dest[k]);
    if (!kc || gd < 0 || n >= RCL_MAX) { logf("new year: regional -- kept club %u/%u: none (cup %u)", g_rk_cup[k], g_rk_idx[k], g_rk_cup[k]); continue; }
    uint32_t ph = canon_h(kc);
    if (!ph) { logf("new year: regional -- kept club %08x has no team record", kc); continue; }
    int ix = rcl_find(c, n, ph);
    if (ix >= 0) { if (c[ix].tier > g_rg[gd].tier) c[ix].tier = g_rg[gd].tier; kept_club[k] = ph; continue; }
    c[n].club = ph; c[n].g = gd; c[n].rank = 999; c[n].tier = g_rg[gd].tier; c[n].to = -1; c[n].fresh = 1; kept_to[k] = n; kept_club[k] = ph; n++;
    logf("new year: regional -- %08x (kept by cup %u, place %d) to league %u", ph, g_rk_cup[k], g_rk_idx[k], g_rk_dest[k]);
  }
  /* 02/12/2026 (RGF_BACK): back to the home league of a lower tier, when not going up */
  for (int i = 0; i < n; i++) {
    if (!(g_rg[c[i].g].flags & RGF_BACK) || c[i].tier < g_rg[c[i].g].tier) continue;
    uint16_t home = rh_home(c[i].club);
    int ht = -1;
    for (int g = 0; g < g_nrg; g++) if (g_rg[g].reg == home) ht = g_rg[g].tier;
    if (home && ht > c[i].tier) {
      logf("new year: regional -- %08x back from %u to its home league %u (tier %d)", c[i].club, g_rg[c[i].g].reg, home, ht);
      c[i].tier = ht;
    }
  }
  /* a reserve with its first team at its tier or below goes down below it */
  for (int pass = 0; pass < 4; pass++)
    for (int i = 0; i < n; i++) {
      int top = rr_top(c, n, c[i].club);
      if (top && c[i].tier < top) {
        logf("new year: regional -- reserve %08x down to tier %d (its first team's tier next season)", c[i].club, top);
        c[i].tier = top;
      }
    }
  /* the fixed-size tiers at their size: an extra club up from below / the worst-placed down.
     30/11/2026: country by country (region). The CONMEBOL pyramid holds Peru, Chile, Colombia, Ecuador, Bolivia... under one
     tier numbering, and the tier was summed over all of them: one free-size league anywhere at that tier (a Bolivian
     department at 2, an Ecuadorian province at 3) switched the rule off for every country, so Peru's Liga 3 groups, Chile's
     Tercera B and the BetPlay B lost a club each season and nobody came up to fill them. */
  int regs[64], nregs = 0;
  for (int g = 0; g < g_nrg; g++) {
    int R = rg_region(g), seen = 0;
    for (int q = 0; q < nregs; q++) seen |= regs[q] == R;
    if (!seen && nregs < 64) regs[nregs++] = R;
  }
#define IN_R(g) (rg_region(g) == R)
  for (int ri = 0; ri < nregs; ri++) {
  int R = regs[ri], frozen = 0;
  for (int q = 0; q < nfrz; q++) frozen |= frz_reg[q] == R;
  if (frozen) continue;                      /* its clubs stay where they are */
  int maxt = 0; for (int g = 0; g < g_nrg; g++) if (IN_R(g) && g_rg[g].tier > maxt) maxt = g_rg[g].tier;
  for (int t = 1; t <= maxt; t++) {          /* lab 18/11/2026: the bottom tier too (the Serie D, filled from the reserve list) */
    int size = 0, fixed = 1, any_t = 0;
    for (int g = 0; g < g_nrg; g++) if (IN_R(g) && g_rg[g].tier == t) { any_t = 1; if (!g_rg[g].size) fixed = 0; size += g_rg[g].size; }
    if (!fixed || !any_t) continue;
    for (int guard = 0; guard < 32; guard++) {
      int have = 0; for (int i = 0; i < n; i++) have += c[i].tier == t && IN_R(c[i].g);
      if (have == size) break;
      int pick = -1;
      if (have < size) {          /* the best placed of the tier below staying there, allowed at t */
        {   /* lab 24/11/2026 (Peru: the 3rd of the accumulated table goes up in place of a reserve; the Liga 3 completed with the
               Nacional's next best): first the cup's campaign order (fl26_join_rfill), a club of the tier below, allowed at t */
          HMODULE swf = GetModuleHandleA("fl26swiss.dll");
          tcuprank_fn rankf = swf ? (tcuprank_fn)(void*)GetProcAddress(swf, "fl26_swiss_tcup_rank") : 0;
          for (int q = 0; q < g_nrfill && pick < 0 && rankf; q++) {
            if (g_rfill_tier[q] != t) continue;
            uint32_t lst[256]; int m = rankf(g_rfill_reg[q], lst, 256);
            for (int j = 0; j < m && pick < 0; j++) {
              int i = rcl_find(c, n, lst[j]);
              if (i < 0 || c[i].tier != t + 1 || g_rg[c[i].g].tier != t + 1 || !IN_R(c[i].g)) continue;
              int top = rr_top(c, n, c[i].club);
              if (top && t < top) continue;
              pick = i;
              logf("new year: regional -- region %d tier %d short of %d: %08x by the campaign of cup %u (place %d)", R, t, size, c[i].club, g_rfill_reg[q], j + 1);
            }
          }
        }
        if (pick < 0)
        for (int i = 0; i < n; i++)
          if (c[i].tier == t + 1 && g_rg[c[i].g].tier == t + 1 && IN_R(c[i].g)) {
            int top = rr_top(c, n, c[i].club);
            if (top && t < top) continue;
            if (pick < 0 || c[i].rank < c[pick].rank) pick = i;
          }
        if (pick < 0) {                                     /* lab 18/11/2026: nothing below -- the reserve list */
          int any = 0;
          for (int q = 0; q < g_nrpool && n < RCL_MAX; q++) {
            if (rcl_find(c, n, g_rpool[q]) >= 0) continue;
            uint32_t ph = canon_h(g_rpool[q]);
            if (!ph) { logf("new year: regional -- reserve club %08x is not in this career (no team record); passed over", g_rpool[q]); continue; }
            int g0 = -1; for (int g = 0; g < g_nrg; g++) if (g_rg[g].tier == t && IN_R(g)) { g0 = g; break; }
            if (g0 < 0) break;
            c[n].club = ph; c[n].g = g0; c[n].rank = 999; c[n].tier = t; c[n].to = -1; c[n].fresh = 1; n++;
            logf("new year: regional -- region %d tier %d short of %d: %08x from the reserve list", R, t, size, ph);
            any = 1; break;
          }
          if (!any) break;
          continue;
        }
        c[pick].tier = t;
        logf("new year: regional -- region %d tier %d short of %d: %08x (place %d) goes up as well", R, t, size, c[pick].club, c[pick].rank);
      } else {                    /* the worst placed staying at t */
        if (t == maxt) break;     /* lab 18/11/2026: nothing below the bottom tier to send it to */
        for (int i = 0; i < n; i++)
          if (c[i].tier == t && g_rg[c[i].g].tier == t && IN_R(c[i].g) && (pick < 0 || c[i].rank > c[pick].rank)) pick = i;
        if (pick < 0) break;
        c[pick].tier = t + 1;
        logf("new year: regional -- region %d tier %d over %d: %08x (place %d) goes down as well", R, t, size, c[pick].club, c[pick].rank);
      }
    }
  }
  }
#undef IN_R
  /* the leagues: the stayers first, then the movers by their home */
  for (int i = 0; i < n; i++) if (c[i].tier == g_rg[c[i].g].tier && !c[i].fresh && !(g_rg[c[i].g].flags & RGF_HOME)) c[i].to = c[i].g;
  for (int i = 0; i < n; i++) if (c[i].to < 0) c[i].to = rg_place(c, n, i, c[i].tier);
  /* 29/11/2026: a league set at its most (fl26_join_rcap): the worst placed of its stayers out */
  static uint32_t cap_out[64]; static uint16_t cap_dest[64]; int ncap_out = 0;
  for (int q = 0; q < g_nrcap; q++) {
    int in_g[RCAP_K], kk = 0;
    for (int j = 0; j < g_rcap_k[q]; j++) { int g = rg_of(g_rcap_reg[q][j]); if (g >= 0) in_g[kk++] = g; }
    if (!kk) continue;
    for (int guard = 0; guard < 32; guard++) {
      int have = 0, pick = -1;
      for (int i = 0; i < n; i++) {
        int to_in = 0, from_in = 0;
        for (int j = 0; j < kk; j++) { to_in |= c[i].to == in_g[j]; from_in |= c[i].g == in_g[j]; }
        if (!to_in) continue;
        have++;
        if (from_in && !c[i].fresh && (pick < 0 || c[i].rank > c[pick].rank)) pick = i;
      }
      if (have <= g_rcap_max[q] || pick < 0) break;
      uint16_t dest = 0;
      for (int o = 0; o < g_nrco && !dest; o++) if (g_rco_team[o] == (c[pick].club >> 14)) dest = g_rco_reg[o];
      int gdest = dest ? rg_of(dest) : -1;
      if (gdest >= 0 && rg_same_pyramid(c[pick].g, gdest)) {   /* a league of the pyramid: its department's Pre Copa */
        c[pick].tier = g_rg[gdest].tier; c[pick].to = gdest;
        logf("new year: regional -- %u.. over its most (%d of %d): %08x (place %d of %u) leaves, to its league %u",
             g_rcap_reg[q][0], have, g_rcap_max[q], c[pick].club, c[pick].rank, g_rg[c[pick].g].reg, dest);
      } else if (dest && ncap_out < 64) {
        c[pick].to = -1;                                       /* on no list of the pyramid; its own list below */
        cap_out[ncap_out] = c[pick].club; cap_dest[ncap_out] = dest; ncap_out++;
        logf("new year: regional -- %u.. over its most (%d of %d): %08x (place %d of %u) leaves, back to league %u",
             g_rcap_reg[q][0], have, g_rcap_max[q], c[pick].club, c[pick].rank, g_rg[c[pick].g].reg, dest);
      } else {
        c[pick].tier = g_rcap_tier[q];
        int to = rg_place(c, n, pick, c[pick].tier);
        logf("new year: regional -- %u.. over its most (%d of %d): %08x (place %d of %u) leaves, to tier %d (league %u)",
             g_rcap_reg[q][0], have, g_rcap_max[q], c[pick].club, c[pick].rank, g_rg[c[pick].g].reg, c[pick].tier, to >= 0 ? g_rg[to].reg : 0);
        if (to < 0) { c[pick].tier = g_rg[c[pick].g].tier; break; }    /* nowhere to go: it stays */
        c[pick].to = to;
      }
    }
    /* and short of it: the best placed of tier <tier> (the Pre Copa) staying there comes in, like a club that enrols -- to the
       set's league with fewest clubs (the zones are evened below) */
    for (int guard = 0; guard < 32; guard++) {
      int have = 0, pick = -1;
      for (int i = 0; i < n; i++) for (int j = 0; j < kk; j++) if (c[i].to == in_g[j]) { have++; break; }
      if (have >= g_rcap_max[q]) break;
      for (int i = 0; i < n; i++)
        if (c[i].to >= 0 && g_rg[c[i].to].tier == g_rcap_tier[q] && c[i].to == c[i].g && rg_same_pyramid(c[i].g, in_g[0])
            && (pick < 0 || c[i].rank < c[pick].rank)) pick = i;
      if (pick < 0) { logf("new year: regional -- %u.. short of its most (%d of %d): nobody at tier %d to come in", g_rcap_reg[q][0], have, g_rcap_max[q], g_rcap_tier[q]); break; }
      int lo = in_g[0];
      for (int j = 1; j < kk; j++) if (rg_count(c, n, in_g[j]) < rg_count(c, n, lo)) lo = in_g[j];
      logf("new year: regional -- %u.. short of its most (%d of %d): %08x (place %d of %u) comes in, to league %u",
           g_rcap_reg[q][0], have, g_rcap_max[q], c[pick].club, c[pick].rank, g_rg[c[pick].g].reg, g_rg[lo].reg);
      c[pick].tier = g_rg[lo].tier; c[pick].to = lo;
    }
  }
  rz_balance(c, n, season);   /* lab 22/11/2026: the zones of a set split again in even parts */
  /* a fixed group over its size passes its newest arrivals to the group of its tier with fewest clubs */
  for (int g = 0; g < g_nrg; g++) {
    if (!g_rg[g].size) continue;
    for (int guard = 0; guard < 16 && rg_count(c, n, g) > g_rg[g].size; guard++) {
      int mv = -1;
      for (int i = n - 1; i >= 0 && mv < 0; i--) if (c[i].to == g && (c[i].g != g || c[i].fresh || (g_rg[g].flags & RGF_HOME))) mv = i;
      if (mv < 0) break;
      int best = -1, bestn = 1 << 30;
      /* lab 09/12/2026 (CONMEBOL prueba 5): first the group most short of its own size. "Fewest clubs" alone sent Paraguay's B Metro
         (17) overflow to a B Nacional group (3) that was full, and the B Metro stayed one short: groups of different sizes */
      for (int h = 0, most = 0; h < g_nrg; h++)
        if (h != g && g_rg[h].tier == g_rg[g].tier && g_rg[h].size && rg_same_pyramid(g, h)) {
          int k = rg_count(c, n, h), d = (int)g_rg[h].size - k;
          if (d > most || (d == most && d > 0 && k < bestn)) { most = d; bestn = k; best = h; }
        }
      if (best < 0)
        for (int h = 0; h < g_nrg; h++)
          if (h != g && g_rg[h].tier == g_rg[g].tier && rg_same_pyramid(g, h)) { int k = rg_count(c, n, h); if (k < bestn) { bestn = k; best = h; } }
      if (best < 0) break;
      c[mv].to = best;
    }
  }
  /* 30/11/2026: a frozen country (a table not a whole season): its clubs back where they were, nobody new on its lists */
  if (nfrz) {
    int back = 0, out = 0;
    for (int i = 0; i < n; i++) {
      if (frz[c[i].g] && !c[i].fresh) { if (c[i].to != c[i].g) back++; c[i].to = c[i].g; }
      else if (c[i].to >= 0 && frz[c[i].to]) { c[i].to = c[i].fresh ? -1 : c[i].g; out++; }
    }
    int nl = 0; for (int g = 0; g < g_nrg; g++) nl += frz[g];
    logf("new year: regional -- %d league(s) frozen with their country: %d move(s) undone, %d club(s) kept out of them", nl, back, out);
  }
  /* write: every league's new list; a mover's slot byte */
  clubrec_fn club = (clubrec_fn)(uintptr_t)(g_base + CLUBREC_RVA);
  int moved = 0;
  uint8_t slotof[RG_MAX];                                      /* lab 18/11/2026: slot 255 = a staying club's (the Serie B) */
  for (int g = 0; g < g_nrg; g++) {
    slotof[g] = g_rg[g].slot;
    if (g_rg[g].slot == 255) {
      slotof[g] = 0x7b;
      for (int i = 0; i < n; i++) if (c[i].g == g && c[i].to == g && !c[i].fresh) { unsigned char* rc = club(blk, c[i].club); if (rc) { slotof[g] = (uint8_t)lay_slot(rc); break; } }
    }
  }
  g_rgl_nxmv = 0;
  for (int i = 0; i < n; i++)
    if (c[i].to >= 0 && (c[i].to != c[i].g || c[i].fresh)) {
      unsigned char* rc = club(blk, c[i].club);
      if (rc) lay_set_slot(rc, slotof[c[i].to]);
      if (((g_rg[c[i].g].flags | g_rg[c[i].to].flags) & RGF_EXT) && g_rgl_nxmv < RGL_XMV) {   /* in or out of the LPF */
        g_rgl_xmv_club[g_rgl_nxmv] = c[i].club; g_rgl_xmv_slot[g_rgl_nxmv] = slotof[c[i].to]; g_rgl_nxmv++;
      }
      moved++;
      logf("new year: regional -- %08x: %u (place %d) -> %u", c[i].club, g_rg[c[i].g].reg, c[i].rank, g_rg[c[i].to].reg);
    }
  for (int g = 0; g < g_nrg; g++) {
    uint32_t lst[CAL_MAXCLUBS]; int m = 0;
    for (int i = 0; i < n && m < CAL_MAXCLUBS; i++) if (c[i].to == g) lst[m++] = c[i].club;
    if (g_rg[g].flags & RGF_EXT) {            /* the league of the game's: its clubs before the pass (rg_ext_door) */
      int k = cal_list(g_rg[g].reg, g_rgl_prev[g]);
      g_rgl_nprev[g] = k > 0 ? k : 0;
    }
    g_rgl_n[g] = m; memcpy(g_rgl_cl[g], lst, sizeof(uint32_t) * (size_t)m);
    rg_set_list(g_rg[g].reg, lst, m, "new year");
  }
  for (int k = 0; k < g_nrk; k++) {   /* LAB-PAR-PARITY: the kept club leaves the leagues of no season it was listed in */
    if (!kept_club[k]) continue;
    for (int e = 0; e < g_rk_nex[k]; e++) {
      uint32_t lst[CAL_MAXCLUBS]; int m0 = cal_list(g_rk_ex[k][e], lst), m = 0;
      for (int i = 0; i < m0; i++) if (!cpo_same(lst[i], kept_club[k])) lst[m++] = lst[i];
      if (m == m0) continue;
      vec32_t va = { lst, lst + m, lst + CAL_MAXCLUBS };
      ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(g_rk_ex[k][e], &va, 1);
      logf("new year: regional -- %08x leaves league %u (%d clubs left)", kept_club[k], g_rk_ex[k][e], m);
    }
  }
  for (int k = 0; k < ncap_out; k++) {   /* 29/11/2026: the clubs a league set at its most left out, back to their own lists */
    uint32_t lst[CAL_MAXCLUBS]; int m = cal_list(cap_dest[k], lst), there = 0;
    if (m < 0) m = 0;
    for (int i = 0; i < m; i++) there |= cpo_same(lst[i], cap_out[k]);
    if (there || m >= CAL_MAXCLUBS) continue;
    unsigned char* r0 = m ? club(blk, lst[0]) : 0;
    lst[m++] = cap_out[k];
    vec32_t va = { lst, lst + m, lst + CAL_MAXCLUBS };
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(cap_dest[k], &va, 1);
    unsigned char* rc = club(blk, cap_out[k]);
    if (rc && r0) lay_set_slot(rc, (uint8_t)lay_slot(r0));
    logf("new year: regional -- %08x back in league %u (%d clubs)", cap_out[k], cap_dest[k], m);
  }
  g_rgl_on = 1; g_rgl_pend = 1; g_rgl_quiet = 0;
  logf("new year: regional pyramid -- %d club(s), %d moved, %d league(s) written", n, moved, g_nrg);
  g_rgl_season = season;
  for (int g = 0; g < g_nrg; g++) rg_shape(g, season, "new year");

}

/* the league's listed clubs are all of the reserve list (and there is one): the Serie C's second group in 2027 holds
   the reserve clubs so that a career takes them in (a club in no league never reaches one), and plays nothing */
static int rg_all_pool(uint16_t cid)
{
  if (!g_nrpool) return 0;
  uint32_t l[CAL_MAXCLUBS]; int m = cal_list(cid, l);
  if (m <= 0) return 0;
  for (int i = 0; i < m; i++) {
    int in = 0;
    for (int q = 0; q < g_nrpool && !in; q++) in = cpo_same(l[i], g_rpool[q]);
    if (!in) return 0;
  }
  return 1;
}
static void rg_reapply(uint16_t cid)
{
  if (!g_rgl_on) return;
  for (int g = 0; g < g_nrg; g++) {
    if (g_rg[g].reg != cid) continue;
    /* 30/11/2026: a league of the game's (RGF_EXT: the LPF 30, Chile's 67, Colombia's 168) is rebuilt by the game from its own
       list at its season start: the clubs the mover sent down stayed on it as well (2028: 05d70133 in 67 and in 480, the Copa
       Chile's field two short and a match with no club, 0x141333485). Its list is the mover's again, as ours are. */
    if (!(g_rg[g].flags & RGF_EXT)) rg_shape(g, g_rgl_season, "door");
    uint32_t now[CAL_MAXCLUBS]; int m = cal_list(cid, now), same = m == g_rgl_n[g];
    for (int i = 0; same && i < m; i++) same = cpo_find(g_rgl_cl[g], g_rgl_n[g], now[i]) >= 0;
    if (same) return;
    uint32_t lst[CAL_MAXCLUBS]; memcpy(lst, g_rgl_cl[g], sizeof(uint32_t) * (size_t)g_rgl_n[g]);
    logf("door(%u): the regional mover's list written again -- the league held %d club(s), the mover's %d", cid, m, g_rgl_n[g]);
    rg_set_list(cid, lst, g_rgl_n[g], "door");
    return;
  }
}
/* lab 02/12/2026 (in-game log of test 10/11): the door of a league of the game's in the pyramid (the LPF), the step before its
   enter_season -- see g_rgl_pend */
static int rg_same_set(const uint32_t* a, int na, const uint32_t* b, int nb)
{
  if (na != nb || na <= 0) return 0;
  for (int i = 0; i < na; i++) if (cpo_find(b, nb, a[i]) < 0) return 0;
  return 1;
}
static void rg_ext_door(uint16_t cid)
{
  if (!g_rgl_on || !g_rgl_pend) return;
  for (int g = 0; g < g_nrg; g++) {
    if (g_rg[g].reg != cid || !(g_rg[g].flags & RGF_EXT)) continue;
    uint32_t now[CAL_MAXCLUBS]; int m = cal_list(cid, now);
    int wrote = 0;
    if (!rg_same_set(now, m, g_rgl_cl[g], g_rgl_n[g])) {
      if (!rg_same_set(now, m, g_rgl_prev[g], g_rgl_nprev[g])) {
        logf("door(%u): a league of the game's holds %d club(s), neither the New Year pass's %d nor last season's %d -- left as it is",
             cid, m, g_rgl_n[g], g_rgl_nprev[g]);
        return;
      }
      uint32_t lst[CAL_MAXCLUBS]; memcpy(lst, g_rgl_cl[g], sizeof(uint32_t) * (size_t)g_rgl_n[g]);
      vec32_t va = { lst, lst + g_rgl_n[g], lst + CAL_MAXCLUBS };
      ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(cid, &va, 1);
      m = cal_list(cid, now); wrote = 1;
    }
    /* the slot bytes of the clubs that went in or out of it, as the pass wrote them */
    void** ow = *(void***)(uintptr_t)(g_base + OWNER_RVA);
    unsigned char* blk = ow ? (unsigned char*)ow[0x48 / 8] : 0;
    clubrec_fn club = (clubrec_fn)(uintptr_t)(g_base + CLUBREC_RVA);
    int fixed = 0;
    for (int i = 0; blk && i < g_rgl_nxmv; i++) {
      unsigned char* rc = club(blk, g_rgl_xmv_club[i]);
      if (!rc || (int)lay_slot(rc) == (int)g_rgl_xmv_slot[i]) continue;
      lay_set_slot(rc, g_rgl_xmv_slot[i]); fixed++;
    }
    if (wrote || fixed)
      logf("door(%u): a league of the game's -- %s; %d of the %d club(s) moved in or out of it had their slot put back",
           cid, wrote ? "the game's season end had put last season's clubs back, the New Year pass's list written again"
                      : "the New Year pass's list in place", fixed, g_rgl_nxmv);
    else if (!g_rgl_quiet) logf("door(%u): a league of the game's holds the New Year pass's %d club(s), the slots as written", cid, m);
    g_rgl_quiet = !(wrote || fixed);   /* the same answer is said once a pass */
    return;
  }
}

/* lab 19/11/2026: leagues that enter a season only mid-way, when fl26swiss has filled them and opens the door for
   them (the Serie C's quadrangulares, two leagues of four filled from the first phase's table): every other time
   the door refuses them and they hold their sleep list (placeholder clubs, given as team ids) -- the eight of the
   last quadrangulares are taken out at the next refusal (New Year, day 41).
     jline fl26_join_rlate <reg> <n> <team ids x n> [<reg> <n> <ids> ...]
     fl26_join_late_open(reg): the next door call for reg says yes (fl26swiss calls register_all right after) */
#define RLATE_MAX 48
#define RLATE_CL 24   /* lab 25/11/2026: the Uruguayan C Torneo Final holds 18 placeholders (was 16) */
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
/* lab 21/11/2026 (Argentina's Interior, born at New Year 2027): a league asleep while its list is exactly its
   placeholder clubs (`jline fl26_join_rsleep <reg> <n> <team ids x n> ...`). The door refuses it then; the New Year
   mover leaves its placeholders out and fills it; with any other list it plays. Read off the list each time, so a
   save loaded later knows it too (no flag kept in memory). */
#define RSL_MAX 16
#define RSL_CL 16
static uint16_t g_rsl[RSL_MAX]; static uint32_t g_rsl_cl[RSL_MAX][RSL_CL]; static int g_rsl_n[RSL_MAX], g_nrsl = 0;
/* lab 22/11/2026: zones kept even (`jline fl26_join_rzones <nsets> (<count> <regs>...)...`): every New Year the clubs of a
   set (a region of the Regional, the Interior's four zones) are split again in even parts, a zone at most one club bigger
   than another -- the Regional's 190 (Litoral Norte, Zona 1) ended 2027 with one club and stopped the pyramid. Stayers
   keep their zone where they can; the arrivals move first [adaptação: the real zones are drawn by distance]. */
#define RZ_MAX 256
static uint16_t g_rz_reg[RZ_MAX]; static uint8_t g_rz_set[RZ_MAX]; static int g_nrz = 0, g_nrzset = 0;
__declspec(dllexport) int fl26_join_rzones(const uint32_t* v, int n)
{
  g_nrz = 0; g_nrzset = 0;
  int p = 0;
  if (!v || n < 1) return 0;
  int ns = (int)v[p++];
  for (int s = 0; s < ns && p < n; s++) {
    int k = (int)v[p++];
    for (int j = 0; j < k && p < n; j++, p++)
      if (g_nrz < RZ_MAX && v[p] <= 0xffff) { g_rz_reg[g_nrz] = (uint16_t)v[p]; g_rz_set[g_nrz] = (uint8_t)s; g_nrz++; }
    g_nrzset = s + 1;
  }
  logf("regional pyramid: %d set(s) of zones kept even (%d zones)", g_nrzset, g_nrz);
  return g_nrzset;
}
/* lab 03/12/2026 (the user, item 5: "zonas de 4 a 6" -- the Regional's zones of 2 and 3 clubs):
     jline fl26_join_rzfit <from season> <min> <max> <n> <first zone of a set x n>
   from the New Year into season <from> on, each set of fl26_join_rzones that begins with one of those zones (a region of
   the Regional) is split in K zones of <min>-<max> clubs, as even as possible: K = ceil(N / max), fewer when a zone
   would have under <min> (N / min, at least 1), the first K of the set. Its clubs in the order of the zones they played
   in (an arrival: the zone the pass gave it) fill the K zones in turn, so no two cross; the zones with one club more
   are the ones that move the fewest clubs off their run (the zones played in grouped in K consecutive runs: a zone
   merges into its neighbour by number). A zone's clubs split between two: its stayers, the best placed first, keep the
   run's zone; the arrivals and the worst placed go next door. The set's other zones are left with no clubs that
   season: refused at the door (rzf_empty), asleep for fl26swiss's lists (fl26_join_asleep) [adaptação: the real zones
   are drawn by distance]. The test: test_rzgeo fit */
#define RZF_MAX 16
static uint16_t g_rzf_host[RZF_MAX]; static int g_nrzf = 0, g_rzf_from = 0, g_rzf_min = 4, g_rzf_max = 6;
__declspec(dllexport) int fl26_join_rzfit(const uint32_t* v, int n)
{
  g_nrzf = 0;
  if (!v || n < 5 || (int)v[3] != n - 4 || v[1] < 2 || v[2] < v[1] || v[2] > 40) {
    logf("regional pyramid: rzfit -- bad line (%d values); the zones are kept even as before", n);
    return 0;
  }
  g_rzf_from = (int)v[0]; g_rzf_min = (int)v[1]; g_rzf_max = (int)v[2];
  for (int i = 4; i < n && g_nrzf < RZF_MAX; i++) g_rzf_host[g_nrzf++] = (uint16_t)v[i];
  logf("regional pyramid: rzfit -- %d set(s) in zones of %d-%d clubs from the season %d", g_nrzf, g_rzf_min, g_rzf_max, g_rzf_from);
  return g_nrzf;
}
/* the rzones set of zone reg when it is a fitted one (its first zone named by rzfit), else -1 */
static int rzf_set_of(uint16_t reg)
{
  for (int k = 0; k < g_nrz; k++) {
    if (g_rz_reg[k] != reg) continue;
    int s = g_rz_set[k];
    for (int q = 0; q < g_nrz; q++) {
      if (g_rz_set[q] != s) continue;
      for (int f = 0; f < g_nrzf; f++) if (g_rzf_host[f] == g_rz_reg[q]) return s;
      return -1;
    }
  }
  return -1;
}
static int rzf_empty(uint16_t cid)
{
  if (!g_nrzf || rzf_set_of(cid) < 0) return 0;
  uint32_t l[CAL_MAXCLUBS];
  return cal_list(cid, l) == 0;
}
static int rzf_ix(const int* gi, int z, int g) { for (int j = 0; j < z; j++) if (gi[j] == g) return j; return -1; }
/* the clubs in order (ord[0..N)) filling K zones of want[] clubs: the zone of each; the cost, every club's distance in
   zones from its run (run[]) */
static int rzf_fill(const int* ord, int N, const int* run, const int* want, int K, int* zone)
{
  int a = 0, in = 0, cost = 0;
  for (int k = 0; k < N; k++) {
    while (a + 1 < K && in >= want[a]) { a++; in = 0; }
    zone[k] = a; in++;
    cost += a > run[k] ? a - run[k] : run[k] - a;
  }
  return cost;
}
static void rz_fit(rcl_t* c, int n, const int* gi, int z)
{
  static int org[RCL_MAX], arr[RCL_MAX], ord[RCL_MAX], run[RCL_MAX], zone[RCL_MAX], tmp[RCL_MAX];
  int stay[64] = { 0 }, had[64] = { 0 }, N = 0;
  for (int i = 0; i < n; i++) {
    int t = rzf_ix(gi, z, c[i].to);
    if (t < 0) continue;
    int o = rzf_ix(gi, z, c[i].g);
    arr[i] = o < 0 || c[i].fresh;
    org[i] = arr[i] ? t : o;                                   /* a stayer: its zone; an arrival: the zone it was given */
    if (!arr[i]) stay[o]++;
    had[org[i]]++; ord[N++] = i;
  }
  if (N < 1) return;
  int K = (N + g_rzf_max - 1) / g_rzf_max;
  if (K * g_rzf_min > N) K = N / g_rzf_min;
  if (K < 1) K = 1;
  if (K > z) K = z;
  /* the runs: the stayers' zones in order grouped in K consecutive runs; a zone with none, the run of the nearest */
  int S[64], ns = 0, to_of[64];
  for (int j = 0; j < z; j++) if (stay[j]) S[ns++] = j;
  if (!ns) for (int j = 0; j < z; j++) S[ns++] = j;
  for (int j = 0; j < z; j++) {
    int best = 0;
    for (int q = 1; q < ns; q++) { int dq = S[q] - j, db = S[best] - j; if ((dq < 0 ? -dq : dq) < (db < 0 ? -db : db)) best = q; }
    to_of[j] = best * K / ns;
  }
  /* the clubs by their zone (stable): the new zones filled in that order, so no two cross */
  for (int a = 1; a < N; a++) for (int b = a; b > 0 && org[ord[b]] < org[ord[b - 1]]; b--) { int t = ord[b]; ord[b] = ord[b - 1]; ord[b - 1] = t; }
  for (int k = 0; k < N; k++) run[k] = to_of[org[ord[k]]];
  /* the sizes: N / K each, the N % K with one more where the clubs move least (every choice tried, up to 16 zones) */
  int want[64], bestw[64], bestc = -1, e = N % K, runs[64] = { 0 };
  for (int k = 0; k < N; k++) runs[run[k]]++;
  if (K <= 16) {
    for (int mask = 0; mask < (1 << K); mask++) {
      int bits = 0; for (int a = 0; a < K; a++) bits += (mask >> a) & 1;
      if (bits != e) continue;
      for (int a = 0; a < K; a++) want[a] = N / K + ((mask >> a) & 1);
      int cost = rzf_fill(ord, N, run, want, K, tmp);
      if (bestc < 0 || cost < bestc) { bestc = cost; memcpy(bestw, want, sizeof(int) * (size_t)K); }
    }
  } else {
    for (int a = 0; a < K; a++) bestw[a] = N / K;
    for (int x = 0; x < e; x++) { int b = -1; for (int a = 0; a < K; a++) if (bestw[a] == N / K && (b < 0 || runs[a] > runs[b])) b = a; bestw[b]++; }
  }
  rzf_fill(ord, N, run, bestw, K, zone);
  /* within a zone's clubs sent to more than one new zone: the stayers (the best placed first) keep their run's zone,
     the arrivals and the worst placed go to the neighbour */
  int moved = 0;
  for (int s0 = 0; s0 < N; ) {
    int s1 = s0;
    while (s1 < N && org[ord[s1]] == org[ord[s0]]) s1++;
    int r = run[s0], cnt_r = 0;
    for (int k = s0; k < s1; k++) cnt_r += zone[k] == r;
    if (cnt_r && cnt_r < s1 - s0 && s1 - s0 <= 64) {
      int pr[64], np = 0;                                       /* the group by keeping priority */
      for (int k = s0; k < s1; k++) pr[np++] = ord[k];
      for (int x = 1; x < np; x++)
        for (int y = x; y > 0; y--) {
          int u = pr[y], v = pr[y - 1];
          int ub = arr[u] != arr[v] ? !arr[u] : c[u].rank < c[v].rank;
          if (!ub) break;
          pr[y] = v; pr[y - 1] = u;
        }
      int others[64], no = 0;
      for (int k = s0; k < s1; k++) if (zone[k] != r) others[no++] = zone[k];
      for (int x = 0; x < np; x++) { ord[s0 + x] = pr[x]; zone[s0 + x] = x < cnt_r ? r : others[x - cnt_r]; }
    }
    s0 = s1;
  }
  int cnt[64] = { 0 };
  for (int k = 0; k < N; k++) { c[ord[k]].to = gi[zone[k]]; cnt[zone[k]]++; moved += zone[k] != run[k]; }
  char before[200], mid[120], after[120]; int bo = 0, mo = 0, ao = 0;
  for (int j = 0; j < z && bo < 180; j++) bo += snprintf(before + bo, sizeof before - (size_t)bo, "%d ", had[j]);
  for (int a = 0; a < K && mo < 100; a++) mo += snprintf(mid + mo, sizeof mid - (size_t)mo, "%d ", runs[a]);
  for (int a = 0; a < K && ao < 100; a++) ao += snprintf(after + ao, sizeof after - (size_t)ao, "%d ", cnt[a]);
  logf("new year: regional -- zones of %u.. fitted (%d-%d): %d club(s) in %d zone(s) of %d (%s-> %s-> %s), %d moved off "
       "their run; zones %d-%d with no clubs this season", g_rg[gi[0]].reg, g_rzf_min, g_rzf_max, N, K, z, before, mid, after,
       moved, K + 1, z);
}
/* lab 02/12/2026 (in-game log of test 12: the Federal A's zones 7/12/10/7 after the New Year 2027, its arrivals all in the zone of
   their region): a set of zones evened out by distance --
     jline fl26_join_rzgeo <nz> <zone regs x nz> <nh> (<home> <distance x nz>)[nh] <nc> (<team id> <distance x nz>)[nc]
                           [the next set ...]
   a club's level of distance to each zone (0 the zone of its area, 1 a neighbour, 2 far, 3 very far): its own row (a
   team id), else its home's (fl26_join_regional's homes), else home 0's. The set is one of fl26_join_rzones' too. Its
   clubs are split so that no zone has two more than another, at the least cost: each club 0, 10, 25, 60 (+35 a level
   more) by its level in its zone, + 10 for a club of the set sent to another zone than its own (of two, the worse
   placed): an arrival goes before a club of the set to a zone as near, a club of the set to a neighbour before an
   arrival far away. in-game log of test 12 replayed: with a club of the set moved only to a zone nearer to it, or a cost even
   by the step, a club of the Chaco went to Zona 4 (Patagonia) rather than Cipolletti one zone along */
#define RZG_MAX 4
#define RZG_Z 8
#define RZG_HOMES 160
#define RZG_CLUBS 256
static int g_nrzg = 0, g_rzg_nz[RZG_MAX], g_rzg_nh[RZG_MAX], g_rzg_nc[RZG_MAX];
static uint16_t g_rzg_zone[RZG_MAX][RZG_Z], g_rzg_home[RZG_MAX][RZG_HOMES];
static uint32_t g_rzg_club[RZG_MAX][RZG_CLUBS];
static uint8_t g_rzg_hd[RZG_MAX][RZG_HOMES][RZG_Z], g_rzg_cd[RZG_MAX][RZG_CLUBS][RZG_Z];
__declspec(dllexport) int fl26_join_rzgeo(const uint32_t* v, int n)
{
  g_nrzg = 0;
  int p = 0;
  while (v && p < n && g_nrzg < RZG_MAX) {
    int k = g_nrzg, nz = (int)v[p];
    if (nz < 2 || nz > RZG_Z || p + 1 + nz + 1 > n) { logf("regional pyramid: rzgeo -- bad line at value %d", p); break; }
    p++;
    for (int j = 0; j < nz; j++) g_rzg_zone[k][j] = (uint16_t)v[p++];
    int ok = 1;
    g_rzg_nh[k] = g_rzg_nc[k] = 0;
    for (int part = 0; part < 2 && ok; part++) {
      int m = p < n ? (int)v[p++] : -1;
      if (m < 0 || p + m * (1 + nz) > n) { ok = 0; break; }
      for (int r = 0; r < m; r++, p += 1 + nz) {
        uint8_t* d;
        if (part == 0) { if (g_rzg_nh[k] >= RZG_HOMES) continue; g_rzg_home[k][g_rzg_nh[k]] = (uint16_t)v[p]; d = g_rzg_hd[k][g_rzg_nh[k]++]; }
        else { if (g_rzg_nc[k] >= RZG_CLUBS) continue; g_rzg_club[k][g_rzg_nc[k]] = v[p] << 14; d = g_rzg_cd[k][g_rzg_nc[k]++]; }
        for (int j = 0; j < nz; j++) d[j] = (uint8_t)(v[p + 1 + j] > 9 ? 9 : v[p + 1 + j]);
      }
    }
    if (!ok) { logf("regional pyramid: rzgeo -- set %d (zones of %u..): bad rows, the set is not used", k, g_rzg_zone[k][0]); break; }
    g_rzg_nz[k] = nz;
    g_nrzg++;
  }
  for (int k = 0; k < g_nrzg; k++)
    logf("regional pyramid: rzgeo -- zones of %u.. (%d) evened out by distance: %d home(s), %d club(s) with a row of their own",
         g_rzg_zone[k][0], g_rzg_nz[k], g_rzg_nh[k], g_rzg_nc[k]);
  return g_nrzg;
}
static int rzg_level(int d) { return d <= 0 ? 0 : d == 1 ? 10 : d == 2 ? 25 : 60 + 35 * (d - 3); }
/* the distance of a club to column j of rzgeo set k */
static int rzg_dist(int k, uint32_t club, int j)
{
  for (int q = 0; q < g_rzg_nc[k]; q++) if ((g_rzg_club[k][q] >> 14) == (club >> 14)) return g_rzg_cd[k][q][j];
  uint16_t h = rh_home(club);
  int def = -1;
  for (int q = 0; q < g_rzg_nh[k]; q++) {
    if (h && g_rzg_home[k][q] == h) return g_rzg_hd[k][q][j];
    if (g_rzg_home[k][q] == 0) def = q;
  }
  return def >= 0 ? g_rzg_hd[k][def][j] : 0;
}
/* the zones gi[0..z) evened out by distance (rzgeo set k): the least-cost split, among the ones with even sizes */
#define RZG_N 128
static int rzg_cost[RZG_N][RZG_Z];
static int rzg_edge(const int* at, int m, int a, int b, int* who)
{
  int best = 1 << 30; *who = -1;
  for (int i = 0; i < m; i++)
    if (at[i] == a && rzg_cost[i][b] - rzg_cost[i][a] <= best) { best = rzg_cost[i][b] - rzg_cost[i][a]; *who = i; }
  return best;
}
/* Bellman-Ford over the zones (an edge a->b: the cheapest club of a sent to b). With src: from every zone of src (1),
   the shortest ways; without: a negative cycle, if any (returns a zone on it, else -1) */
static int rzg_bf(const int* at, int m, int z, const int* src, int* dist, int* pre, int* via)
{
  for (int a = 0; a < z; a++) { dist[a] = src ? (src[a] ? 0 : 1 << 29) : 0; pre[a] = -1; via[a] = -1; }
  int last = -1;
  for (int it = 0; it < z; it++) {
    last = -1;
    for (int a = 0; a < z; a++) {
      if (dist[a] >= 1 << 29) continue;
      for (int b = 0; b < z; b++) {
        if (a == b) continue;
        int who, w = rzg_edge(at, m, a, b, &who);
        if (who < 0 || w >= 1 << 29) continue;
        if (dist[a] + w < dist[b]) { dist[b] = dist[a] + w; pre[b] = a; via[b] = who; last = b; }
      }
    }
    if (last < 0) return -1;
  }
  return last;   /* still relaxing after z rounds: a negative cycle reaches it */
}
static int rzg_solve(int* at, int m, int z, const int* want)
{
  int dist[RZG_Z], pre[RZG_Z], via[RZG_Z], cnt[RZG_Z];
  for (int guard = 0; guard < 4 * RZG_N; guard++) {
    int x = rzg_bf(at, m, z, 0, dist, pre, via);
    if (x >= 0) {                                        /* a cheaper split of the same sizes: go round the cycle */
      for (int k = 0; k < z; k++) x = pre[x];
      int start = x, mv[RZG_Z], to[RZG_Z], nm = 0;
      do { mv[nm] = via[x]; to[nm] = x; nm++; x = pre[x]; } while (x != start && nm < z);
      for (int k = 0; k < nm; k++) at[mv[k]] = to[k];
      continue;
    }
    for (int a = 0; a < z; a++) cnt[a] = 0;
    for (int i = 0; i < m; i++) cnt[at[i]]++;
    int src[RZG_Z], any = 0;
    for (int a = 0; a < z; a++) { src[a] = cnt[a] > want[a]; any |= src[a]; }
    if (!any) return 1;
    rzg_bf(at, m, z, src, dist, pre, via);
    int b = -1;
    for (int a = 0; a < z; a++) if (cnt[a] < want[a] && dist[a] < 1 << 29 && (b < 0 || dist[a] < dist[b])) b = a;
    if (b < 0) return 0;
    int mv[RZG_Z], to[RZG_Z], nm = 0;
    for (int y = b; pre[y] >= 0 && nm < z; y = pre[y]) { mv[nm] = via[y]; to[nm] = y; nm++; }
    for (int k = 0; k < nm; k++) at[mv[k]] = to[k];
  }
  return 0;
}
static int rz_geo(rcl_t* c, int n, const int* gi, int z, int k)
{
  int col[RZG_Z];                                        /* each zone's column in the rzgeo set */
  for (int j = 0; j < z; j++) {
    col[j] = -1;
    for (int q = 0; q < g_rzg_nz[k]; q++) if (g_rzg_zone[k][q] == g_rg[gi[j]].reg) col[j] = q;
    if (col[j] < 0) { logf("new year: regional -- zones of %u..: zone %u has no column in rzgeo; evened out without distances", g_rg[gi[0]].reg, g_rg[gi[j]].reg); return 0; }
  }
  int idx[RZG_N], at[RZG_N], best[RZG_N], m = 0, d[RZG_N][RZG_Z], own[RZG_N];
  for (int i = 0; i < n; i++) {
    int zj = -1; for (int j = 0; j < z; j++) if (c[i].to == gi[j]) zj = j;
    if (zj < 0) continue;
    if (m >= RZG_N) { logf("new year: regional -- zones of %u..: over %d clubs; evened out without distances", g_rg[gi[0]].reg, RZG_N); return 0; }
    idx[m] = i; at[m] = zj; own[m] = -1;
    for (int j = 0; j < z; j++) { d[m][j] = rzg_dist(k, c[i].club, col[j]); if (c[i].g == gi[j] && !c[i].fresh) own[m] = j; }
    for (int j = 0; j < z; j++) {
      int cost = rzg_level(d[m][j]) + (own[m] >= 0 && j != own[m] ? 10 : 0);
      cost *= 16384;     /* the costs go by 5: the tie-breaks of 128 clubs (255 at most each) never outweigh one */
      if (own[m] >= 0 && j != own[m]) cost += 255 - (c[i].rank > 255 ? 255 : c[i].rank);   /* its worst placed first */
      rzg_cost[m][j] = cost;
    }
    m++;
  }
  int cnt0[RZG_Z] = { 0 };
  for (int q = 0; q < m; q++) cnt0[at[q]]++;
  int base = m / z, extra = m % z, bestc = -1, want[RZG_Z], bestw[RZG_Z];
  for (int mask = 0; mask < (1 << z); mask++) {          /* which zones have the one club more */
    int bits = 0; for (int j = 0; j < z; j++) bits += (mask >> j) & 1;
    if (bits != extra) continue;
    for (int j = 0; j < z; j++) want[j] = base + ((mask >> j) & 1);
    int tr[RZG_N]; memcpy(tr, at, sizeof(int) * (size_t)m);
    if (!rzg_solve(tr, m, z, want)) continue;
    int cost = 0; for (int q = 0; q < m; q++) cost += rzg_cost[q][tr[q]];
    if (bestc < 0 || cost < bestc) { bestc = cost; memcpy(best, tr, sizeof(int) * (size_t)m); memcpy(bestw, want, sizeof want); }
  }
  if (bestc < 0) { logf("new year: regional -- zones of %u..: no even split by distance; evened out without them", g_rg[gi[0]].reg); return 0; }
  int moved = 0;
  char before[120], after[120]; int bo = 0, ao = 0;
  for (int j = 0; j < z; j++) {
    bo += snprintf(before + bo, sizeof before - (size_t)bo, "%d ", cnt0[j]);
    ao += snprintf(after + ao, sizeof after - (size_t)ao, "%d ", bestw[j]);
  }
  for (int q = 0; q < m; q++) {
    if (best[q] == at[q]) continue;
    int i = idx[q];
    logf("new year: regional -- %08x to zone %u (distance %d), not %u (distance %d)%s", c[i].club, g_rg[gi[best[q]]].reg,
         d[q][best[q]], g_rg[gi[at[q]]].reg, d[q][at[q]], own[q] < 0 ? "" : own[q] == at[q] ? ": it played there" : "");
    c[i].to = gi[best[q]]; moved++;
  }
  int sum = 0; for (int q = 0; q < m; q++) sum += d[q][best[q]];
  logf("new year: regional -- zones of %u.. evened out by distance: %d club(s), %d moved (%s-> %s), distances %d in all",
       g_rg[gi[0]].reg, m, moved, before, after, sum);
  return 1;
}
static void rz_balance(rcl_t* c, int n, int season)
{
  for (int s = 0; s < g_nrzset; s++) {
    int gi[64], z = 0;
    for (int k = 0; k < g_nrz && z < 64; k++) {
      if (g_rz_set[k] != s) continue;
      for (int g = 0; g < g_nrg; g++) if (g_rg[g].reg == g_rz_reg[k]) { gi[z++] = g; break; }
    }
    if (z < 2) continue;
    if (g_nrzf && season > 0 && season + 1 >= g_rzf_from && rzf_set_of(g_rg[gi[0]].reg) == s) { rz_fit(c, n, gi, z); continue; }
    int geo = -1;                                        /* lab 02/12/2026: a set evened out by distance (rzgeo) */
    for (int k = 0; k < g_nrzg && geo < 0; k++) {
      if (g_rzg_nz[k] != z) continue;
      int all = 1;
      for (int j = 0; j < z && all; j++) { int in = 0; for (int q = 0; q < z; q++) in |= g_rzg_zone[k][q] == g_rg[gi[j]].reg; all = in; }
      if (all) geo = k;
    }
    if (geo >= 0 && z <= RZG_Z && rz_geo(c, n, gi, z, geo)) continue;
    int total = 0, cnt[64];
    for (int j = 0; j < z; j++) { cnt[j] = rg_count(c, n, gi[j]); total += cnt[j]; }
    int moved = 0;
    char before[200]; int bo = 0;
    for (int j = 0; j < z && bo < 180; j++) bo += snprintf(before + bo, sizeof before - (size_t)bo, "%d ", cnt[j]);
    for (int guard = 0; guard < 512; guard++) {
      int hi = 0, lo = 0;
      for (int j = 1; j < z; j++) { if (cnt[j] > cnt[hi]) hi = j; if (cnt[j] < cnt[lo]) lo = j; }
      if (cnt[hi] - cnt[lo] <= 1) break;
      /* the club to move: an arrival of the zone first (the newest), else its worst-placed stayer */
      int mv = -1;
      for (int i = n - 1; i >= 0 && mv < 0; i--) if (c[i].to == gi[hi] && (c[i].g != gi[hi] || c[i].fresh)) mv = i;
      if (mv < 0) for (int i = 0; i < n; i++) if (c[i].to == gi[hi] && (mv < 0 || c[i].rank > c[mv].rank)) mv = i;
      if (mv < 0) break;
      c[mv].to = gi[lo]; cnt[hi]--; cnt[lo]++; moved++;
    }
    if (moved) {
      char after[200]; int ao = 0;
      for (int j = 0; j < z && ao < 180; j++) ao += snprintf(after + ao, sizeof after - (size_t)ao, "%d ", cnt[j]);
      logf("new year: regional -- zones of %u.. kept even: %d club(s), %d moved (%s-> %s)", g_rg[gi[0]].reg, total, moved, before, after);
    }
  }
}
__declspec(dllexport) int fl26_join_rsleep(const uint32_t* v, int n)
{
  g_nrsl = 0;
  for (int i = 0; v && i + 1 < n && g_nrsl < RSL_MAX; ) {
    int k = g_nrsl, m = (int)v[i + 1];
    if (m < 1 || m > RSL_CL || i + 2 + m > n) { logf("regional pyramid: rsleep -- bad line at value %d", i); break; }
    g_rsl[k] = (uint16_t)v[i]; g_rsl_n[k] = m;
    for (int j = 0; j < m; j++) g_rsl_cl[k][j] = v[i + 2 + j] << 14;
    g_nrsl++; i += 2 + m;
  }
  logf("regional pyramid: %d league(s) asleep while they hold their placeholders (rsleep)", g_nrsl);
  return g_nrsl;
}
static int rsleep_is(uint16_t cid)
{
  for (int g = 0; g < g_nrg; g++) if (g_rg[g].reg == cid && (g_rg[g].flags & RGF_HOLD)) return 1;   /* lab 27/11/2026: a holding league never opens */
  int k = -1;
  for (int j = 0; j < g_nrsl; j++) if (g_rsl[j] == cid) k = j;
  if (k < 0) return 0;
  uint32_t now[CAL_MAXCLUBS]; int m = cal_list(cid, now);
  if (m != g_rsl_n[k]) return 0;
  for (int j = 0; j < m; j++) {
    int hit = 0;
    for (int q = 0; q < g_rsl_n[k] && !hit; q++) hit = (now[j] >> 14) == (g_rsl_cl[k][q] >> 14);
    if (!hit) return 0;
  }
  return 1;
}
__declspec(dllexport) int fl26_join_late_open(uint32_t reg)
{
  int k = rlate_of((uint16_t)reg);
  if (k < 0) return 0;
  g_rlate_open[k] = 1;
  logf("rlate: %u opened for its mid-season entry", (unsigned)reg);
  return 1;
}
/* 1: refused (and its sleep list written back when it holds anything else); 0: not one of these, or opened */
static int rlate_door(uint16_t cid)
{
  int k = rlate_of(cid);
  if (k < 0) return 0;
  if (g_rlate_open[k]) { g_rlate_open[k] = 0; logf("door(%u): a mid-season league, opened by fl26swiss -- let in", cid); return 0; }
  uint32_t now[CAL_MAXCLUBS], lst[RLATE_CL]; int m = cal_list(cid, now), nl = 0;
  for (int j = 0; j < g_rlate_n[k]; j++) { uint32_t h = canon_h(g_rlate_cl[k][j]); if (h) lst[nl++] = h; }
  int same = m == nl;
  for (int j = 0; same && j < m; j++) same = cpo_find(lst, nl, now[j]) >= 0;
  if (!same && nl > 0) {
    vec32_t va = { lst, lst + nl, lst + RLATE_CL };
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(cid, &va, 1);
    logf("door(%u): a mid-season league asleep -- its %d placeholder club(s) written back (it held %d)", cid, nl, m);
  }
  logf("door(%u) refused by us: it enters mid-season, when fl26swiss fills it", cid);
  return 1;
}

/* closed[]: the ids this teardown closes for having no league of the game's in their region */

/* ==== end of the lab mover ==== */
static void cal_exchange(const uint16_t* closed, int nclosed)
{
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  if (!blk) return;
  clubrec_fn club = (clubrec_fn)(uintptr_t)(g_base + CLUBREC_RVA);
  for (int i = 0; i < g_ncpair; i++) {
    cpair_t* p = &g_cpair[i];
    int has_up = 0, has_low = 0;
    for (int j = 0; j < nclosed; j++) { has_up |= closed[j] == p->up; has_low |= closed[j] == p->low; }
    if (!has_up || !has_low || g_cpair_done[i]) continue;
    uint32_t ta[CAL_MAXCLUBS], tb[CAL_MAXCLUBS], la[CAL_MAXCLUBS], lb[CAL_MAXCLUBS], down[CAL_MAXCLUBS], up[CAL_MAXCLUBS];
    uint8_t pa[CAL_MAXCLUBS], pb[CAL_MAXCLUBS];
    int ra = cal_table(p->up, ta, pa), rb = cal_table(p->low, tb, pb);
    int na = cal_list(p->up, la), nb = cal_list(p->low, lb);
    if (ra <= 0 || rb <= 0 || na <= 0 || nb <= 0) {
      logf("new year: %u<->%u -- no table or no clubs (%d/%d rows, %d/%d clubs), nobody moves", p->up, p->low, ra, rb, na, nb);
      continue;
    }
    /* the slot bytes of a club staying in each league, before anybody moves */
    unsigned char* sa = club(blk, la[0]); unsigned char* sb = club(blk, lb[0]);
    uint32_t slot_up = sa ? lay_slot(sa) : 0x7b, slot_low = sb ? lay_slot(sb) : 0x7b;
    int r = cal_swap(ta, pa, ra, la, &na, tb, pb, rb, lb, &nb, p->n, p->skip, cal_eligible, down, up);
    if (r <= 0) {
      logf("new year: %u<->%u -- %s, nobody moves", p->up, p->low,
           r == -1 ? "a table is not a whole season" : r == -2 ? "a club is not in the league its table says" : "not enough clubs");
      continue;
    }
    for (int k = 0; k < r; k++) {
      unsigned char* c = club(blk, down[k]); if (c) lay_set_slot(c, slot_low);
      c = club(blk, up[k]);                  if (c) lay_set_slot(c, slot_up);
    }
    vec32_t va = { la, la + na, la + CAL_MAXCLUBS }, vb = { lb, lb + nb, lb + CAL_MAXCLUBS };
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(p->up, &va, 1);
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(p->low, &vb, 1);
    g_cpair_done[i] = 1;
    logf("new year: %u<->%u -- %d down (%08x %08x %08x) %d up (%08x %08x %08x); lists %d/%d%s",
         p->up, p->low, r, down[0], r > 1 ? down[1] : 0, r > 2 ? down[2] : 0,
         r, up[0], r > 1 ? up[1] : 0, r > 2 ? up[2] : 0, na, nb, p->skip ? " (a group of a set)" : "");
  }
}
/* B333: see g_calcup_top */
static void cal_cup_give(int i)
{
  uint16_t cup = g_builder_extra[i], top = g_calcup_top[i];
  if (!top || g_calcup_given[i]) return;
  uint32_t had[CAL_MAXCLUBS], la[CAL_MAXCLUBS];
  int nh = cal_list(cup, had), na = cal_list(top, la);
  if (na <= 0) { logf("calendar cup %u: its league %u has no clubs yet (%d), left as it is", cup, top, na); return; }
  g_calcup_given[i] = 1;
  vec32_t v = { la, la + na, la + CAL_MAXCLUBS };
  ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(cup, &v, 1);
  int nn = cal_list(cup, had);
  logf("calendar cup %u: had %d clubs, given %u's %d -> %d (B333: no season pass gives them)", cup, nh, top, na, nn);
}
#else
static void cal_exchange(const uint16_t* closed, int nclosed) { (void)closed; (void)nclosed; }
static void rg_reapply(uint16_t cid) { (void)cid; }
static void rg_ext_door(uint16_t cid) { (void)cid; }
static void rg_pass_new(void) { }
static int rg_all_pool(uint16_t cid) { (void)cid; return 0; }
static int rlate_door(uint16_t cid) { (void)cid; return 0; }
static int rsleep_is(uint16_t cid) { (void)cid; return 0; }
static int rzf_empty(uint16_t cid) { (void)cid; return 0; }
static void regional_exchange(const uint16_t* c, int n, unsigned char* b, uint32_t m) { (void)c; (void)n; (void)b; (void)m; }
static int g_nrg = 0; static const uint16_t* g_rg_all = 0; static int g_rg_nall = 0;
static void cal_cup_give(int i) { (void)i; }
static int july_relist(uint16_t id) { (void)id; return 0; }
static void watch_log(const char* when, const vec16_t* in, int always) { (void)when; (void)in; (void)always; }
static void ext_snap(void) {}
static int rg_active(void) { return 0; }
#endif
/* lab 21/11/2026: is this league asleep (its placeholder clubs only, rsleep)? fl26swiss hides it from the competition
   list while it is -- the Interior of Argentina is 2027's, not 2026's */
__declspec(dllexport) int fl26_join_asleep(uint32_t id) { return id <= 0xffff ? rsleep_is((uint16_t)id) || rzf_empty((uint16_t)id) : 0; }

/* B333: v: n pairs {calendar cup, the league it takes clubs from}, for cups fl26_join_builder_extra
   already named. Returns the number matched. */
__declspec(dllexport) int fl26_join_cal_cups(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  int k = 0;
  memset(g_calcup_top, 0, sizeof g_calcup_top);
  for (int j = 0; j < n; j++)
    for (int i = 0; i < g_nbuilder_extra; i++)
      if (g_builder_extra[i] == v[2 * j]) { g_calcup_top[i] = v[2 * j + 1]; k++; break; }
  logf("calendar cups given their league's clubs when they join a season (B333): %d of %d", k, n);
  return k;
}

/* v: n triples (upper, lower, clubs each way), the upper pairs first. Returns the number kept.
   The third's high byte: the upper's last clubs passed over, given to the groups before this one
   (a group set under one league, January-December: huliaanos 26.11.2026). */
__declspec(dllexport) int fl26_join_cal_pairs(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  if (n > MAX_CPAIR) n = MAX_CPAIR;
  for (int i = 0; i < n; i++) {
    g_cpair[i].up = v[3 * i]; g_cpair[i].low = v[3 * i + 1];
    unsigned lo = v[3 * i + 2] & 0xffu, sk = v[3 * i + 2] >> 8;
    g_cpair[i].n = (uint8_t)(lo > CAL_MAXCLUBS || sk >= CAL_MAXCLUBS ? 0 : lo);
    g_cpair[i].skip = (uint8_t)(sk >= CAL_MAXCLUBS ? 0 : sk);
  }
  g_ncpair = n;
  memset(g_cpair_done, 0, sizeof g_cpair_done);
  logf("calendar-year pairs of ours exchanged at New Year: %d", n);
  return n;
}

/* ---- the season-end split ----
 *
 * Measured 2026-09-23 at two July rollovers. The season-end filter 0x141365c50 hands the mover
 * 0x141365110 one list per region group, and the mover exchanges clubs between each league A
 * and the league below it, B (+0x7e), using both final tables. Two cases break that:
 *   - A league with no season table at all (49 and 60 lost theirs at New Year). The game's
 *     answer is to send the WHOLE group down the no-movement path 0x141365ed0 -- nobody in
 *     England was promoted either, and every table carried on into the next season.
 *   - A has a table but B has none (Ligue 2 never gets one): the mover writes B's new list
 *     from an empty table, so B ends up holding only the clubs relegated into it. That
 *     emptied Ligue 2 and our 49 down to 3 clubs.
 * Erasing such leagues from the list (the first two attempts, in fl26seasonend) avoids the
 * damage but also keeps them out of the apply, so they are never closed, never re-admitted,
 * and play the new season on the old table.
 *
 * So the list is split here: every league that cannot be moved properly (no table of its
 * own, or a league below it without one) goes through the game's own no-movement path,
 * which re-lists its current members and lets the apply close and re-open it; the rest go
 * to the mover as before. The filter's all-or-nothing check is switched off by
 * fl26seasonend, which reads the byte this module sets at SPLIT_FLAG_RVA. */
#define MOVER_RVA   0x1365110  /* mover(ctx, vec_u16* ids, u8 fixSlots)                     */
#define DEGEN_RVA   0x1365ed0  /* relist(ctx, vec_u16* ids): OUTPUT = current members, no moves */
#define HASTAB_RVA  0x1590750  /* has_season_table(u16 id) -> bool (what the filter asks)   */
#define SPLIT_FLAG_RVA 0x252eef0 /* byte read by fl26seasonend's trampoline: 1 = split is live */
static const unsigned char SIG_MOVER[15] = {               /* mov [rsp+18],r8b; mov [rsp+10],rdx; mov [rsp+8],rcx */
  0x44,0x88,0x44,0x24,0x18, 0x48,0x89,0x54,0x24,0x10, 0x48,0x89,0x4c,0x24,0x08 };
static unsigned char* g_tramp_mover = 0;
static uint16_t g_mv_list[MAX_LIST], g_dg_list[MAX_LIST];
static vec16_t  g_mv_vec, g_dg_vec;
typedef char (*hastab_fn)(uint64_t id);
typedef void (*degen_fn)(void* ctx, vec16_t* ids);

static void ensure_tables(const vec16_t* in);
vec16_t* mover_pre(void* ctx, vec16_t* in)
{
  ensure_tables(in);
  log_tables();
  watch_log("season end", in, 1);
  if (!in || !in->b || in->e < in->b) return in;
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

/* Observation: which of ours (and Ligue 2, Serie B) hold a season table right now. Measured
 * 2026-09-23: at the July rollover 49, 60, 81, 98, 100, 109, 110 and 144 had none although the
 * door had admitted them a season earlier. Logged on every registration day so the log shows
 * whether the table never appears or goes away mid-season. */
static int has_table(uint16_t id)
{
  return g_base && (((hastab_fn)(uintptr_t)(g_base + HASTAB_RVA))(id) & 1);
}

static void log_tables(void)
{
  if (!g_base) return;
  hastab_fn has = (hastab_fn)(uintptr_t)(g_base + HASTAB_RVA);
  char yes[400], no[400]; int py = 0, pn = 0; yes[0] = no[0] = 0;
  /* ours, our split phases, then Ligue 2 / Serie B and Scotland's shipped split (133 total,
     134-136 phases) as yardsticks: a split total of ours ends its season with no table and
     nobody goes up or down (#70, #79); does the game's own total ever get one? */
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

/* ---- a season that ends without a final table ----
 *
 * A season header entry (0xb4, keyed by 0x1415451a0(id)) holds two sub-records of 0x58:
 * +0 key, +4 u16 season year, +8 up to 20 table indices. The table byte +0x314 is not "exists"
 * but "final": mid-season every shipped league has it clear (surveyed 2026-09-23, day 333),
 * and it is set by 0x141313cd0, which writes the final positions by kind and then flags the
 * sub-record for +0x2fc -- but only if 0x141546c70 agrees, and that gate walks every round and
 * wants every match played. has_season_table() only counts a flagged sub-record, so a league
 * with one unplayed match ends its season with no table, and the season-end filter then sends
 * it down the no-movement path. 49, 60 and 61 carried unplayable doubles from the time the
 * builder and register_all both admitted them.
 *
 * Here, at the season-end split and for ours only: if the sub-record for +0x2fc exists and is
 * not final, it is finalised through the game's own 0x141313cd0 with the gate opened for that
 * one call. Nothing else is touched. */
#define GETCTX_RVA   0x14b6a60   /* returns the object whose +0x78 is the standings object  */
#define KEYOF_RVA    0x15451a0   /* (u32* out, u16 id): the header key of a competition     */
#define ACTIVATE_RVA 0x1313cd0   /* (ctx, u16 id): fill the table for +0x2fc, then switch it on */
#define GATE1_RVA    0x1313d47   /* je (74 4f) after 0x141546c70 in the switch-on            */
#define GATE2_RVA    0x13140d6   /* je rel32 (0f 84) after 0x141546c70 in the kind-1 filler  */
#define TABBASE_IMM  0x158df94   /* u32 immediate: where the tables start (hdr patches move it) */
#define TABCOUNT_IMM 0x158f383   /* u32 immediate: how many tables (cmp ebx, n in the allocator) */
#define HDRCOUNT_IMM 0x14fd4e5   /* u32 immediate: how many header entries (mov r9d, n)       */
/* The header and pool as the patched code has them (fl26hdr255: 255 entries, 595 tables at
   0xb34c; the FL 2027 standings step, tools/standings.py: 1024 entries, 2400 tables at the old
   end of the grown object, 0x3a2ef0). 0 when the code is not one of those shapes. */
static uint32_t pool_entries(uint32_t* tabbase_out, uint32_t* ntab_out)
{
  uint32_t b = *(const uint32_t*)(uintptr_t)(g_base + TABBASE_IMM);
  uint32_t n = *(const uint32_t*)(uintptr_t)(g_base + TABCOUNT_IMM);
  uint32_t k = *(const uint32_t*)(uintptr_t)(g_base + HDRCOUNT_IMM);
  if (k < 100 || k > 4096 || n < 1 || n > 8192 || b < k * 0xb4) return 0;
  if (b + (uint64_t)n * 0x187c > 0x39a8f0 && b < 0x3a2ef0) return 0;
  *tabbase_out = b;
  if (ntab_out) *ntab_out = n;
  return k;
}
typedef uint64_t (*getctx_fn)(void);
typedef void (*keyof_fn)(uint32_t* out, uint64_t id);
typedef void (*activate_fn)(uint64_t ctx, uint64_t id);
static void ensure_tables(const vec16_t* in)
{
  if (!g_base) return;
  hastab_fn has = (hastab_fn)(uintptr_t)(g_base + HASTAB_RVA);
  uint32_t tabbase, ntab, entries = pool_entries(&tabbase, &ntab);
  if (!entries) return;
  uint64_t ctx = ((getctx_fn)(uintptr_t)(g_base + GETCTX_RVA))();
  if (!ctx) return;
  const unsigned char* std = *(const unsigned char* const*)(uintptr_t)(ctx + 0x78);
  if (!std) return;
  int month = game_month(), held = 0;
  for (int i = 0; i < g_nids; i++) {
    uint16_t id = g_ids[i];
    unsigned char* rec = (unsigned char*)find_record(id);
    if (!rec) continue;
    /* ... and an August-May league is half way through its season at New Year
       (SPLIT-TABLE-YEAR, see aug_may_finalise_now) */
    if (!aug_may_finalise_now(calyr(id), month)) { held++; continue; }
    /* A calendar-year league of ours is half way through its season at the July split: only the
       split of its own region group (New Year) may finalise it. */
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
        if (t0 < 0 || (uint32_t)t0 >= ntab) continue;      /* no table built for it */
        if (y < earliest) earliest = y;
        if (y == cur) cur_final = std[tabbase + (size_t)t0 * 0x187c + 0x314] != 0;
      }
      break;
    }
    /* Only the season that is ending. A league whose +0x2fc is already 0xffff was closed
     * earlier (49/60/61 at New Year, as the calendar-year ids they reuse): finalising some
     * other sub-record for it gave an empty table, the mover then rewrote the league from it
     * and left 49 and 60 with no clubs (2026-09-23). Those stay on the no-movement path. */
    (void)earliest;
    if (cur_final == 0) year = cur;
    if (year == 0xffff) continue;
    /* Switching the flag alone leaves every row at position -1: the switch-on first fills the
     * table by the regulation's kind (0x141313b00 / db0 / 4070, none of which reads the ctx
     * argument), and it picks the sub-record by +0x2fc. So +0x2fc is pointed at the built one
     * for the call and put back afterwards. */
    uint16_t was = cur;
    *(uint16_t*)(rec + 0x2fc) = (uint16_t)year;
    /* The switch-on and the kind-1 filler both ask 0x141546c70 first, and for these ids it
     * says no (2026-09-23: 49/60/61 identical to 11 in every flag that gate reads directly, so
     * the refusal comes from its walk over the season's rounds). Both branches are opened for
     * this one call and closed again straight after. */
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
  if (held) logf("season end (month %d): %d August-May league(s) of ours mid-season, not finalised", month, held);
}

/* ---- a new season that enters without its table ----
 *
 * Measured 2026-09-23 (day 242 of the third season): 11, 49, 60 and 61 play the new season and
 * results land in its table, but +0x2fc (the season year everything else reads the table by)
 * is not set. enter_season 0x14158f420 computes the season's year from its first match date
 * and then looks for a sub-record of that year in the competition's header entry:
 *   - none: a new one is built (0x14158f9b0) and 0x14158fd90 writes the year to +0x2fc;
 *   - one already there: it is rebuilt only for ids 0x67 and 0x3a (a local flag set at the
 *     top of the function); for anyone else the call returns false and +0x2fc stays 0xffff.
 * 49/60/61 reuse shipped calendar-year ids and already hold a sub-record for the new year by
 * the time the July builder asks, so they fall in the second case. 11 fails even earlier:
 * 0x141546800 returns its +0x2fc, which the July teardown never reset (still 2025, a final
 * table), and anything other than 0xffff is refused at once.
 *
 * So, for ours and only when the builder's door asks (return address 0x1413ac37e):
 *   before -- a +0x2fc whose sub-record is final (that season is over) is put back to 0xffff,
 *             the teardown value, so the call is not refused outright;
 *   after  -- if the call still said no and +0x2fc is 0xffff, the sub-record of the new year is
 *             rebuilt the way the game does it for 0x67/0x3a (0x14158f870, then 0x14158f9b0 with
 *             flag 0), provided none of its tables is final. The new year is today's year: the
 *             builder runs in July and our leagues start in August. */
#define DOOR_RET_RVA 0x13ac37e   /* enter_season's return address inside the door          */
#define SUBRESET_RVA 0x158f870   /* (u8* subrecord): clear its tables                        */
#define SUBFILL_RVA  0x158f9b0   /* (u8* entry, u16 year, u8 flag): build the year's tables  */
#ifndef TODAY_OFF   /* u32 date in the edit block, 8 past the day counter: 0x19115ec under the 0.3.0 set */
#define TODAY_OFF    (lay_today() + 8)   /* low word = year */
#endif
typedef void (*subreset_fn)(unsigned char* sub);
typedef void (*subfill_fn)(unsigned char* entry, uint64_t year, uint64_t flag);

/* ---- another career in the same run ----
 *
 * g_door_yes, g_cal_shut and g_cal_midseason are one career's memory, and only the July list
 * clears them. A second career built in the same run of the game -- or another save loaded --
 * inherited them: antonimus 2026-10-25, two new careers in a calendar-year world in one run.
 * The first one's New Year marked 11 49 60 61 62 74 closed and its day-0 register_all let
 * them in; the second one's New Year then passed over them ("closed this season"), so the old
 * door YES held, and every register_all after took them for "already in a season"
 * ("appended 4 -> 5 (6 of ours already in a season)"): Uruguay, Paraguay, Peru, Ecuador and the
 * Chilean second division played no season at all. Another timeline is told by the game date:
 * it goes back, or leaps further on than any two of our hooks are ever apart; or a New Year
 * list comes on a date no later than the last one (two careers built on the same 1 January).
 * The memory is then what a fresh run has. */
static int g_seen_date = -1, g_ny_date = -1;
static int game_date(void)
{
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  const unsigned char* blk = owner ? (const unsigned char*)owner[0x48 / 8] : 0;
  if (!blk) return -1;
  int t = *(const uint16_t*)(blk + TODAY_OFF - 8), y = *(const uint16_t*)(blk + TODAY_OFF);
  return t >= 365 || y < 1990 || y > 2200 ? -1 : y * 365 + t;
}
static void timeline_check(const char* where, int newyear)
{
  int d = g_base ? game_date() : -1;
  if (d < 0) return;
  /* a year and more: a career's July list alone is a year apart, and July clears all three anyway */
  int y = d / 365, other = g_seen_date >= 0 && (d < g_seen_date || d > g_seen_date + 400);
  if (newyear && g_ny_date >= 0 && d <= g_ny_date) other = 1;
  if (other) {
    memset(g_door_yes, 0, sizeof g_door_yes);
    memset(g_cal_shut, 0, sizeof g_cal_shut);
    g_cal_midseason = -1; g_reg_logged = 0; g_why_lines = 0; g_ny_date = -1;   /* B488: unknown, not "New Year passed" */
    logf("another career or save in this run (%s, game date %d/%d -> %d/%d): door and New Year memory cleared",
         where, g_seen_date / 365, g_seen_date % 365, y, d % 365);
  }
  if (newyear) g_ny_date = d;
  g_seen_date = d;
}

/* The header entry of `id` and the table base, or NULL. */
static unsigned char* season_entry(uint16_t id, unsigned char** std_out, uint32_t* tabbase_out)
{
  if (!g_base) return 0;
  uint32_t tabbase, entries = pool_entries(&tabbase, 0);
  if (!entries) return 0;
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

/* -1 no sub-record of that year, 0 none of its tables final, 1 at least one final. */
static int sub_final(const unsigned char* e, const unsigned char* std, uint32_t tabbase,
                     uint16_t year, int* h_out)
{
  uint32_t ntab = 0x258, tb;
  pool_entries(&tb, &ntab);       /* 600 as shipped; the patched code's count otherwise */
  for (int h = 0; h < 2; h++) {
    const unsigned char* s = e + 4 + h * 0x58;
    if (*(const uint32_t*)s == 0xffffffff || *(const uint16_t*)(s + 4) != year) continue;
    int fin = 0;
    for (int j = 0; j < 20; j++) {
      int32_t t = *(const int32_t*)(s + 8 + j * 4);
      if (t < 0) break;
      if ((uint32_t)t < ntab && std[tabbase + (size_t)t * 0x187c + 0x314]) fin = 1;
    }
    if (h_out) *h_out = h;
    return fin;
  }
  return -1;
}

/* B488: the game's month (1..12, the byte after the year, as reg_post reads it), -1 unread */
static int game_month(void)
{
  if (!g_base) return -1;
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  const unsigned char* blk = owner ? (const unsigned char*)owner[0x48 / 8] : 0;
  if (!blk) return -1;
  int m = blk[TODAY_OFF + 2];
  return m >= 1 && m <= 12 ? m : -1;
}

/* B488: entered into a season that is still running, as the save holds it (see join_why): +0x2fc
   names a year, the standings header has that year's sub-record, and none of its tables is final.
   0 when anything is missing or the pool is not where it was -- the id then goes in as before. */
static int season_live(uint16_t id)
{
  const unsigned char* rec = find_record(id);
  if (!rec) return 0;
  uint16_t cur = *(const uint16_t*)(rec + 0x2fc);
  if (cur == 0xffff) return 0;
  unsigned char* std; uint32_t tabbase;
  unsigned char* e = season_entry(id, &std, &tabbase);
  if (!e) return 0;
  int fin = sub_final(e, std, tabbase, cur, 0), cal = calyr(id), month = game_month();
  int live = saved_season_live(fin, cal, month);
  if (live && fin == 1)
    logf("register_all: %u -- season %u final before July (ended in May/June, or closed at New Year by 0.4.0): still its season until July", id, cur);
  return live;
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
  uint16_t year = *(const uint16_t*)(blk + TODAY_OFF);
  unsigned char* std; uint32_t tabbase; int h = -1;
  unsigned char* e = season_entry(id, &std, &tabbase);
  int fin = e ? sub_final(e, std, tabbase, year, &h) : -1;
  /* A final season of this very year, from July on, is a season that has ended, not the one
   * entering: the two phases of an Apertura/Clausura split share the competition's header
   * entry, and the Clausura played January-May 2026 made season 2026 final -- the one the
   * Apertura asks for when it enters in September 2026. Refused, 191 and 74 were left at
   * +0x2fc 0xffff and kept no table all season (2026-09-29; two of the nine matches of
   * every round were never dated either). A league whose season runs August-May has no final
   * season of the year it is entering, and a January-December one enters at New Year. */
  if (fin == 1 && blk[TODAY_OFF + 2] >= 7) {
    logf("enter %u: season %u sub-record is final but over (month %u) -- rebuilt for the new season",
         id, year, (unsigned)blk[TODAY_OFF + 2]);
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

/* CALL-style, same frame discipline as bld_handler: the mover's first three instructions
 * spill r8, rdx and rcx into our 0x28 area. */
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

/* ---- the teardown: where a season is really closed ----
 *
 * Measured 2026-09-23. At every rollover the rebuild driver 0x141314fc0 hands 0x141314350 the
 * list of competitions whose season ends that day (built from the exe's static event table),
 * and for each of them it finalises the table (0x141313cd0), clears its calendar days, deletes
 * its match records (0x140af1ed0 over the 0x32c8 records at edit+0xe9ff08), closes it
 * (0x141363210) and puts +0x2fc back to 0xffff. Only then does the builder let it in again.
 *
 * Our ids are not in that table, so from the second season on none of that happened to them:
 * +0x2fc stayed on 2025, enter_season refused them (it refuses anything whose +0x2fc is not
 * 0xffff), every club's league record carried on counting (76 games after two seasons) and
 * the old seasons' matches stayed in the match array. 49/60/61 had the opposite problem: as
 * shipped calendar-year ids they are in the New Year list, so they were torn down in the
 * middle of their August-May season.
 *
 * So: on the July list (the European group, recognised by shipped id 2 as elsewhere in this
 * module) our ids are appended; on every other list they are taken out. The caller's vector is
 * not touched. */
#define TEARDOWN_RVA 0x1314350   /* teardown(ctx, vec_u16* ids)                                */
static const unsigned char SIG_TEARDOWN[14] = {   /* mov [rsp+10],rdx; push rbp/rsi/rdi/r12/r13/r14 */
  0x48,0x89,0x54,0x24,0x10, 0x55, 0x56, 0x57, 0x41,0x54, 0x41,0x55, 0x41,0x56 };
unsigned char* g_tramp_teardown = 0;
static uint16_t g_td_list[MAX_LIST];
static vec16_t  g_td_vec;
static int g_rollback_only;

/* The daily driver supplies its original context. Bypass the list-expansion
 * hook so a replacement Caribbean draw cannot close other competitions. */
__declspec(dllexport) int fl26_join_close_caribbean(void* ctx, const uint16_t* ids)
{
  typedef char (*native_teardown_fn)(void*, vec16_t*);
  if (!ctx || !g_tramp_teardown || !ids || ids[0]<176 || ids[0]>1023 ||
      ids[1]!=ids[0]+1024 || ids[2]!=ids[0]+2048 ||
      ids[3]<176 || ids[3]>1023 || ids[3]==ids[0]) return 0;
  uint16_t exact[4];
  memcpy(exact,ids,sizeof exact);
  vec16_t list={exact,exact+4,exact+4};
  ((native_teardown_fn)(uintptr_t)g_tramp_teardown)(ctx,&list);
  return 1;
}

__declspec(dllexport) int fl26_join_close_central_probe(void* ctx, const uint16_t* ids)
{
  typedef char (*native_teardown_fn)(void*, vec16_t*);
  if (!ctx || !g_tramp_teardown || !ids) return 0;
  const int masters[]={0,5,6};
  for (int i=0;i<3;i++)
    if (ids[masters[i]]<176 || ids[masters[i]]>1023) return 0;
  for (int i=1;i<5;i++) if (ids[i]!=ids[0]+1024*i) return 0;
  for (int i=1;i<3;i++) if (ids[6+i]!=ids[6]+1024*i) return 0;
  for (int i=1;i<9;i++)
    for (int j=0;j<i;j++) if (ids[i]==ids[j]) return 0;
  uint16_t exact[9];
  memcpy(exact,ids,sizeof exact);
  vec16_t list={exact,exact+9,exact+9};
  ((native_teardown_fn)(uintptr_t)g_tramp_teardown)(ctx,&list);
  return 1;
}
/* Roll back the isolated six-master Leagues Cup registration as one edition. */
__declspec(dllexport) int fl26_join_rollback_leagues(void* ctx, const uint16_t* masters)
{
  typedef char (*native_teardown_fn)(void*, vec16_t*);
  if (!ctx || !g_tramp_teardown) return 0;
  if (!masters) return 1; /* Readiness query before any native registration. */
  uint16_t ids[60];
  for (int b=0;b<6;b++) {
    if (masters[b]<176 || masters[b]>1023) return 0;
    for (int i=0;i<b;i++) if (masters[i]==masters[b]) return 0;
    for (int t=0;t<10;t++) ids[b*10+t]=masters[b]+1024*t;
  }
  vec16_t list={ids,ids+60,ids+60};
  ((native_teardown_fn)(uintptr_t)g_tramp_teardown)(ctx,&list);
  return 1;
}

__declspec(dllexport) int fl26_join_rollback_leagues_stage_ids(void* ctx, uint16_t master, unsigned ties)
{
  typedef char (*native_teardown_fn)(void*, vec16_t*);
  if (!ctx || !g_tramp_teardown || master<176 || master>1023 || (ties!=2 && ties!=4)) return 0;
  uint16_t ids[5];
  int n=(int)ties+1;
  for (int i=0;i<n;i++) ids[i]=master+1024*i;
  vec16_t list={ids,ids+n,ids+n};
  ((native_teardown_fn)(uintptr_t)g_tramp_teardown)(ctx,&list);
  return 1;
}

__declspec(dllexport) int fl26_join_rollback_leagues_stage(void* ctx, uint16_t master)
{
  return master>=706 && master<=708 && fl26_join_rollback_leagues_stage_ids(ctx,master,master==706 ? 4 : 2);
}

__declspec(dllexport) int fl26_join_close_leagues_edition_ids(void* ctx, const uint16_t* masters)
{
  typedef char (*native_teardown_fn)(void*, vec16_t*);
  if (!ctx || !g_tramp_teardown || !masters) return 0;
  uint16_t ids[71], *p=ids;
  for (int i=0;i<9;i++) {
    uint16_t reg=masters[i];
    if (reg<176 || reg>1023) return 0;
    for (int j=0;j<i;j++) if (masters[j]==reg) return 0;
    int ties=i<6 ? 9 : i==6 ? 4 : 2;
    for (int t=0;t<=ties;t++) *p++=(uint16_t)(reg+1024*t);
  }
  vec16_t list={ids,p,p};
  ((native_teardown_fn)(uintptr_t)g_tramp_teardown)(ctx,&list);
  return 1;
}

__declspec(dllexport) int fl26_join_close_leagues_edition(void* ctx)
{
  const uint16_t masters[]={700,701,702,703,704,705,706,707,708};
  return fl26_join_close_leagues_edition_ids(ctx,masters);
}

vec16_t* teardown_pre(uint64_t ctx, vec16_t* in)
{
  (void)ctx;
  if (g_rollback_only) return in;
  if (!in || !in->b || in->e < in->b) return in;
  int n = (int)(in->e - in->b), k = 0, euro = 0, changed = 0;
  if (n + g_nids + g_ntd_extra + MOVED_N > MAX_LIST) return in;
  for (int j = 0; j < n; j++) if (in->b[j] == 2) { euro = 1; break; }
  { int ny = 0; for (int j = 0; j < n; j++) if (in->b[j] == 8) { ny = 1; break; }
    timeline_check("teardown", ny);
    if (ny) watch_log("new year teardown", in, 1); }
  rg_pass_new();   /* a new pass: the last New Year's lists are no longer this one's (the exchange below sets it again) */
  if (euro) memset(g_door_yes, 0, sizeof g_door_yes);   /* a new season: nobody let in yet */
  if (euro) { g_cal_midseason = 1; memset(g_cal_shut, 0, sizeof g_cal_shut); g_reg_logged = 0; g_why_lines = 0;
              memset(g_cpair_done, 0, sizeof g_cpair_done); }
  char buf[320]; int p = 0; buf[0] = 0;
  for (int j = 0; j < n; j++) {
    uint16_t id = in->b[j];
    if (euro ? calyr(id) : ((ours(id) && !calyr(id)) || td_extra(id) || moved(id))) {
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
      if (dup || !find_record(id) || calyr(id)) continue;
      g_td_list[k++] = id; changed++;
      if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
    }
    for (int i = 0; i < MOVED_N; i++) {
      uint16_t id = MOVED[i][0]; int dup = 0;
      for (int j = 0; j < k; j++) if (g_td_list[j] == id) { dup = 1; break; }
      if (dup || !moved(id)) continue;
      g_td_list[k++] = id; changed++;
      if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
    }
    for (int i = 0; i < g_ntd_extra; i++) {
      uint16_t id = g_td_extra[i]; int dup = 0;
      for (int j = 0; j < k; j++) if (g_td_list[j] == id) { dup = 1; break; }
      if (dup || !find_record(id)) continue;
      g_td_list[k++] = id; changed++;
      if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
    }
  }
  /* Any other list: a calendar-year league of ours closes with the shipped leagues of its own
     region -- the season group the list is. */
  int cadd = 0, cdup = 0; char cbuf[160]; int cp = 0; cbuf[0] = 0;
  uint16_t alone[MAX_IDS]; int nalone = 0;   /* closed here with no league of the game's in their region */
  uint16_t withgame[MAX_IDS]; int ngame = 0; /* closed here with one (B494: only for the log) */
  /* The New Year list is the one with shipped id 8, as the July list is the one with 2. A
     calendar-year league of ours in a region with no league of the game's (Norway and Sweden
     in the modpack, regions 39 and 45) never has a mate on any list: it was never closed, the
     mid-season mark held, and on day 41 it was "already in a season" -- no second season, and
     in the first one it never started at all (GitHub #124: "Norway ... the league never
     starts"). Such a league closes with the New Year list. */
  int newyear = 0;
  for (int j = 0; j < n; j++) if (in->b[j] == 8) { newyear = 1; break; }
  if (!euro) {
    for (int i = 0; i < g_ncal; i++) {
      uint16_t id = g_cal[i]; int dup = 0, mate = 0, game = 0;
      const unsigned char* rec = find_record(id);
      if (!rec) continue;
      int reg = rec_region(rec);
      for (int j = 0; j < k; j++) {
        if (g_td_list[j] == id) dup = 1;
        else if (!ours(g_td_list[j]) && rec_region(find_record(g_td_list[j])) == reg) {
          mate = 1;
          /* B315: our own cup of that country (on the New Year list as a calendar cup) is no
             league of the game's -- the exchange below goes by this one */
          int cup = 0;
          for (int c = 0; c < g_nbuilder_extra; c++) cup |= g_builder_extra[c] == g_td_list[j];
          if (!cup) game = 1;
        }
      }
      /* Already on the list -- a shipped calendar-year id the game closes itself (Uruguay on
         93 in a new country of its own, no shipped league in its region): it closes all the
         same, so the door's memory of it goes too. Kept, the July door YES and the mid-season
         mark held it out on day 41 and it played no second season (2026-10-01: "door(93)
         refused ... joins on day 41", then 13 of ours "already in a season", 93 without). */
      if (dup) { if (id < ID_SLOTS) { g_door_yes[id] = 0; g_cal_shut[id] = 1; } cdup++; if (!game) alone[nalone++] = id; else withgame[ngame++] = id; continue; }
      if (id < ID_SLOTS && g_cal_shut[id]) continue;
      if ((!mate && !newyear) || k >= MAX_LIST) continue;
      g_td_list[k++] = id; changed++; cadd++;
      if (!game) alone[nalone++] = id; else withgame[ngame++] = id;
      if (id < ID_SLOTS) { g_door_yes[id] = 0; g_cal_shut[id] = 1; }
      if (cp < (int)sizeof cbuf - 8) cp += snprintf(cbuf + cp, sizeof cbuf - (size_t)cp, "%u ", id);
    }
  }
  if (cadd || cdup) g_cal_midseason = 0;
  if (nalone && g_ncpair) cal_exchange(alone, nalone);
  if (newyear && g_nrg) {   /* lab 21/11/2026: Argentina's pyramid (the LPF, a league of the game's, shares its region) */
    void** ow = *(void***)(uintptr_t)(g_base + OWNER_RVA);
    unsigned char* bk = ow ? (unsigned char*)ow[0x48 / 8] : 0;
    g_rg_all = g_td_list; g_rg_nall = k;
    if (bk) regional_exchange(alone, nalone, bk, 0);
    g_rg_all = 0; g_rg_nall = 0;
  }
  if (ngame && g_ncpair) cal_left(alone, nalone, withgame, ngame);
  if (cdup) logf("teardown: %d calendar-year league(s) of ours on the list itself, closed with it", cdup);
  if (!changed) return in;
  if (cadd) logf("teardown: calendar-year leagues of ours closed with their region: [%s]", cbuf);
  g_td_vec.b = g_td_list; g_td_vec.e = g_td_list + k; g_td_vec.c = g_td_list + MAX_LIST;
  logf("teardown: %d ids, ours (and moved ones of the game) %s: [%s]", n, euro ? "added" : "kept out", buf);
  return &g_td_vec;
}

/* CALL-style: the teardown's first instruction spills rdx into our 0x28 area. */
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

/* ---- install ---- */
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

/* 0 ok; 2/3/4 = register_all hook signature/alloc/protect; 12/13/14 the same for enter_season;
   22/23/24 the builder; 32/33/34 the door; 42/43/44 the flag setter; 52/53/54 the New Year close; 62/63/64 the season-end mover; 72/73/74 the teardown; 9 = bad configuration.
   `logpath` may be NULL or empty: then the log lives in memory only, drained by the loader. */
/* Cup-only worlds need the original teardown entry point, without league hooks. */
__declspec(dllexport) int fl26_join_install_rollback(uint64_t exe_base)
{
  if (!exe_base) return 9;
  if (g_tramp_teardown) return g_base==exe_base ? 0 : 9;
  g_base=exe_base;
  g_rollback_only=1;
  return hook((unsigned char*)(uintptr_t)(exe_base+TEARDOWN_RVA), SIG_TEARDOWN, 14,
              (void*)teardown_handler,&g_tramp_teardown);
}

__declspec(dllexport) int fl26_join_install(uint64_t exe_base, uint64_t cave_addr,
                                            const uint16_t* ids, int nids, const char* logpath)
{
  if (!ids || nids < 1 || nids > MAX_IDS) return 9;
  g_base = exe_base; g_cave = (volatile uint32_t*)(uintptr_t)cave_addr;
  g_nids = nids;
  for (int i = 0; i < nids; i++) g_ids[i] = ids[i];
  g_path[0] = 0;
  if (logpath && logpath[0] && strlen(logpath) < sizeof g_path) strcpy(g_path, logpath);

  /* Check every prologue before touching any, so a mismatch leaves the game unmodified
     rather than half hooked. */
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

/* copy and clear the pending log text; returns bytes copied */
/* Competitions added only to the calendar-year season builder. They are deliberately
   not g_ids: no register_all, league door, promotion or league teardown behaviour applies. */
__declspec(dllexport) int fl26_join_builder_extra(const uint16_t* ids, int n)
{
  if ((!ids && n) || n < 0 || n > MAX_IDS) return -1;
  g_nbuilder_extra = n;
  for (int i = 0; i < n; i++) g_builder_extra[i] = ids[i];

  char buf[160]; list_ids(g_builder_extra, g_nbuilder_extra, buf, sizeof buf);
  logf("calendar-year builder extras: %d ids [%s]", g_nbuilder_extra, buf);
  return n;
}

/* B234, the door list. Outside the start-of-career state the builder never reads its include
 * list: it asks 0x141367290 (its only caller is the builder) for the season's competitions, and
 * that list leaves our super cups out whatever their conf code or flag -- the national cups next
 * to them are on it, 267/270/276/278/284 are not (2026-10-26, run 3: on the include list, never
 * at the door). After the list is made, ours go on its end, so they reach the door after the
 * game's own, as the shipped super cup (128) does. The vector is the builder's own, grown with
 * the game's reserve so the builder frees what the game allocated. */
#define LIST_RVA    0x1367290   /* season_list(obj, events, vec_u16* out)                     */
#define RESERVE_RVA 0x0b09c50   /* vec_u16 reserve(vec, new capacity in elements)             */
static const unsigned char SIG_LIST[15] = {   /* push rbp/rdi/r14; sub rsp,20; mov rdi,r8; mov r14,rdx */
  0x40,0x55, 0x57, 0x41,0x56, 0x48,0x83,0xec,0x20, 0x49,0x8b,0xf8, 0x4c,0x8b,0xf2 };
unsigned char* g_tramp_list = 0;
void list_post(vec16_t* out)
{
  if (!g_euro_build || !g_njuly || !out || !out->b || out->e < out->b) return;
  typedef void (*reserve_fn)(vec16_t*, uint64_t);
  reserve_fn reserve = (reserve_fn)(uintptr_t)(g_base + RESERVE_RVA);
  char buf[160]; int p = 0, added = 0; buf[0] = 0;
  for (int i = 0; i < g_njuly; i++) {
    uint16_t id = g_july_extra[i]; int dup = 0;
    const unsigned char* rec = find_record(id);
    if (!rec || (*(const uint32_t*)(rec + 0x84) == 1 && listed_n(rec) < 2)) continue;
    for (uint16_t* q = out->b; q < out->e; q++) if (*q == id) { dup = 1; break; }
    if (dup) continue;
    if (out->e >= out->c) reserve(out, (uint64_t)(out->e - out->b) + 8);
    if (out->e >= out->c) break;
    *out->e++ = id; added++;
    if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
  }
  if (added) logf("July door list: %d super cup(s)/league(s) of ours appended [%s] -> %d ids", added, buf,
                  (int)(out->e - out->b));
}

/* CALL-style: run the list, then append. The list function's home stores ([rsp+8..0x18] at its
 * entry) land in our 0x28 area. */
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

/* B234: the super cups of our August-May leagues, for the July builder.
   v is n pairs: { regulation id, its runtime conf code } (the conf is only logged: the record's
   own is read and put back at the build). */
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
  /* Only the July super cups need the door list, so its hook goes on here, not with the others:
     a mismatch costs this fix alone, never the module. */
  if (g_njuly && !g_tramp_list && g_base) {
    int r = hook((unsigned char*)(uintptr_t)(g_base + LIST_RVA), SIG_LIST, 15, (void*)list_handler, &g_tramp_list);
    if (r) logf("July door list: hook at %llx failed (%d) -- the super cups stay off the door list",
                (unsigned long long)(g_base + LIST_RVA), r);
    else logf("July door list: hook live (%llx)", (unsigned long long)(g_base + LIST_RVA));
  }
  return g_njuly;
}

/* Runtime confederation for calendar-year cups added to the season builder.
   v is n pairs: { regulation id, runtime conf code }. */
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

/* Ids that go on the July teardown list only (split-season group phases): they are closed
   with our leagues but never appended to register_all. Call after fl26_join_install.
   Returns the number kept, or -1 on a bad list. */
__declspec(dllexport) int fl26_join_teardown_extra(const uint16_t* ids, int n)
{
  if (!ids || n < 0 || n > MAX_TD_EXTRA) return -1;
  for (int i = 0; i < n; i++) g_td_extra[i] = ids[i];
  g_ntd_extra = n;
  logf("teardown extras (July list only): %d ids", n);
  return n;
}

/* ---- a region's season type, chosen by the world ----
 *
 * 0x141576140(int* region) answers a region's season type from a table of 25 (region, type)
 * pairs the function builds on its stack from .rdata: 0 the European season (August-May), 1
 * the calendar year (Brazil 16, Chile 18, Colombia 19, China 21, United States 23, Japan 24,
 * Saudi Arabia 28), 2 and 3 two more that only unused regions and Argentina (17) carry. A region
 * not in the table gets 5, which fl26augseason turns into 0 for our regions 29..127. The answer
 * drives the whole season: the career's start date (0x1412695b0), and the filter 0x141365c50
 * that picks, at every turn of the season (July, New Year), the competitions whose season
 * ends then -- the same filter fl26seasonend hooks, which calls this function for every region
 * but France's and Italy's.
 *
 * A world file's `season <region> <type>` lines override it: a new country that plays
 * February to December (type 1) closes at New Year with the calendar-year regions, and its
 * leagues are January-December leagues for fl26join (calyr) and fl26swiss (their dates) --
 * the loader passes both lists from the same lines. Without a season line nothing is hooked
 * and every region answers exactly what it did.
 *
 * The function is pure (it reads the region and nothing else, and writes nothing but its own
 * stack), so it is replaced whole: the first fourteen bytes become a jump to stype_handler,
 * which never returns into the original. The table is read back from .rdata at install and
 * checked against the 25 pairs below first; a different build is refused, not guessed at. */
#define STYPE_RVA 0x1576140
static const unsigned char SIG_STYPE[14] = {    /* mov r11,rsp; sub rsp,0xe8; mov rax,[rip+...] */
  0x4c,0x8b,0xdc, 0x48,0x81,0xec,0xe8,0x00,0x00,0x00, 0x48,0x8b,0x05,0xef };
/* the .rdata halves in the order the function stores them, then the one pair it writes itself */
static const uint32_t STYPE_RDATA[12] = {
  0x298b9c0, 0x298b9b0, 0x298b9d0, 0x298b9e0, 0x298ba10, 0x298b9f0,
  0x298ba00, 0x298ba50, 0x298ba20, 0x298ba30, 0x298ba60, 0x298ba40 };
/* FL27 (31.10.2026, FL_2027.exe) plays region 17 January-December (type 1, FL26: 3): the regions
   and their order are the check, a type the exe gives is taken from it */
static uint32_t STYPE_EXPECT[25][2] = {
  {2,0},{4,0},{5,0},{3,0},{7,0},{6,0},{22,0},{8,0},{9,0},{27,0},{15,0},{10,0},{11,0},{12,0},
  {14,2},{13,2},{16,1},{18,1},{23,1},{19,1},{17,3},{20,3},{21,1},{28,1},{24,1} };
#define NREGIONS 256                   /* regions 0..255 (fl26caps' regions step, FL 2027) */
static uint8_t g_stype[NREGIONS];
static int g_stype_live = 0;
unsigned char* g_tramp_stype = 0;       /* made by hook(), never called: the handler answers alone */
uint32_t stype_handler(const int32_t* region)
{
  int32_t r = *region;
  if (r >= 0 && r < NREGIONS && g_stype[r] != 0xff) return g_stype[r];
  if (!r) return 5;
  for (int i = 0; i < 25; i++) if ((int32_t)STYPE_EXPECT[i][0] == r) return STYPE_EXPECT[i][1];
  return (r >= 29 && r < NREGIONS) ? 0 : 5;   /* fl26augseason's answer for ours, the game's for the rest */
}
/* a region of the game's calendar-year ones the world file plays August-May */
static int moved_region(int r)
{
  if (!g_stype_live || r < 0 || r >= NREGIONS || g_stype[r] != 0) return 0;
  for (int i = 0; i < 25; i++) if ((int)STYPE_EXPECT[i][0] == r) return STYPE_EXPECT[i][1] == 1;
  return 0;
}

/* v: n pairs (region, type), type 0..3. Call after fl26_join_install. Returns the number of
   regions set, -1 on a bad list, -2 when the exe's table is not the one above (nothing hooked),
   -3 when the hook could not be written. */
__declspec(dllexport) int fl26_join_season_types(const uint8_t* v, int n)
{
  if ((!v && n) || n < 0 || n > NREGIONS || !g_base) return -1;
  memset(g_stype, 0xff, sizeof g_stype);
  int k = 0;
  for (int i = 0; i < n; i++) {
    uint8_t r = v[2 * i], t = v[2 * i + 1];
    if (t > 3) continue;                 /* r is a byte: every region 0..255 has its entry */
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
  char buf[400]; int p = 0;
  for (int r = 0; r < NREGIONS && p < (int)sizeof buf - 12; r++)
    if (g_stype[r] != 0xff) p += snprintf(buf + p, sizeof buf - (size_t)p, "%d:%u ", r, g_stype[r]);
  buf[p] = 0;
  logf("season types from the world file (region:type, 0 August-May, 1 January-December): %s", buf);
  return k;
}

/* ---- fl26reg128: old careers get their full regions back ----
 *
 * fl26reg128 keeps the full region (0..127) in the byte at +0x2fe of every regulation record,
 * marks it with 0x5a at +0x2ff (the parser writes the mark right after the region setter),
 * and keeps min(region, 63) in the old 6-bit field (+0x30c bits 7..12); every reader now
 * reads the byte. A Master League save made before it carries 0xffff there (the reset value)
 * or the old Competition.bin d0 bits 18..26 (at most 0x1ff), and never the mark. Loaded as
 * is, every competition of that career would show a junk region.
 *
 * So the records are put right whenever the game recounts them: 0x1414bc0a0 (rcx = a mode
 * block) runs after every mode-copy write-back, at mode-data creation and on load. A BEFORE
 * hook walks the live edit block's records and gives every unmarked row region = its 6-bit
 * field, and the mark. A career saved before the module never had a region above 63
 * (fl26reg64 at most), so the 6-bit field IS its region -- region 63 included, which a
 * plain consistency test could not have told from a junk 64. A marked row is left alone,
 * so a new career pays one compare per record.
 *
 * The row count comes from the block constructor's own imm (0x1414b87dd `mov r14d, N`, 300
 * stock, 600 under fl26caps), never from a guess: this writes, unlike find_record. */
#define RECOUNT_RVA 0x14bc0a0
static const unsigned char SIG_RECOUNT[16] = {  /* mov [rsp+18],rbx; push rbp,rsi,rdi,r12..r15 */
  0x48,0x89,0x5c,0x24,0x18, 0x55, 0x56, 0x57, 0x41,0x54, 0x41,0x55, 0x41,0x56, 0x41,0x57 };
#define REG128_RVA 0x1541639   /* the getter 0x1415415f0's read, as fl26reg128 writes it */
static const unsigned char REG128_NEW[7] = { 0x0f,0xb6,0x80,0xfe,0x02,0x00,0x00 };  /* movzx eax, byte [rax+0x2fe] */
#define REGCTOR_RVA 0x14b87dd  /* block constructor: mov r14d, <regulation rows> */
unsigned char* g_tramp_recount = 0;
static int g_regions_live = 0;
static volatile uint32_t g_regions_fixed = 0, g_regions_passes = 0;

static int reg128_live(void)
{
  return g_base && !memcmp((const void*)(uintptr_t)(g_base + REG128_RVA), REG128_NEW, sizeof REG128_NEW);
}

static uint32_t reg_rows(void)
{
  const unsigned char* p = (const unsigned char*)(uintptr_t)(g_base + REGCTOR_RVA);
  if (p[0] == 0x41 && p[1] == 0xbe) {
    uint32_t n = *(const uint32_t*)(p + 2);
    if (n >= 1 && n <= REG_CAP) return n;
  }
  return 300;
}

/* B488 finding (16.11.2026), counted here and NOT acted on: the tester's GigaPack log has "745
   regulation record(s) of an old career" on a load AND on a career built in the same run (recount
   3), i.e. every row of every career comes here unmarked, not only old ones -- the mark does not
   survive the mode copy or the save. If +0x2fe still holds the full region then, a region above
   63 (the tester's GigaPack: 194 regions, January-December ones up to 131) is cut to 63 below. Whether it does is not known from
   the code; these count the rows whose byte was above 63 with the 6-bit field at 63 (a full
   region the line below would cut), for the log to answer it. Old careers (fl26reg64, at most 63)
   can show such a byte too (d0 bits 18..26), so a count alone does not prove it. */
static volatile uint32_t g_regions_cut = 0;
static uint16_t g_regions_cut_id = 0; static uint8_t g_regions_cut_was = 0;
static int repair_block(unsigned char* block)
{
  unsigned char* rec = block + reg_off();
  uint32_t rows = reg_rows();
  int fixed = 0;
  for (uint32_t i = 0; i < rows; i++, rec += REG_STRIDE) {
    if (*(const uint16_t*)rec == 0) continue;            /* unused row */
    if (rec[0x2ff] == REG128_MARK) continue;               /* written by fl26reg128's parser */
    if (rec[0x2fe] > 63 && ((*(const uint32_t*)(rec + 0x30c) >> 7) & 63) == 63) {
      if (!g_regions_cut++) { g_regions_cut_id = *(const uint16_t*)rec; g_regions_cut_was = rec[0x2fe]; }
    }
    rec[0x2fe] = (unsigned char)((*(const uint32_t*)(rec + 0x30c) >> 7) & 63);
    rec[0x2ff] = REG128_MARK;
    fixed++;
  }
  return fixed;
}

/* `block` is the recount's own argument (or 0): a block of the edit block's type -- the recount
   walks its regulations at the same offset fl26caps gives reg_off() (0x1414bc1bc: array + 0x314)
   -- so it is repaired as well as the live edit block, when it is another one. */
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

void recount_pre(unsigned char* block)
{
  int n = repair_regions(block);
  g_regions_passes++;
  if (n) {
    g_regions_fixed += (uint32_t)n;
    static int logged = 0;
    if (logged++ < 40) logf("regions: %d regulation record(s) of an old career given their region from the 6-bit field (recount %u); "
                            "B488: %u so far had a byte above 63 cut to 63 (first: %u, byte %u)", n, g_regions_passes,
                            (unsigned)g_regions_cut, (unsigned)g_regions_cut_id, (unsigned)g_regions_cut_was);
  }
}

/* BEFORE-hook on the recount: every argument register is put back. 7 pushes + 0x20 keeps the
   stack 16-aligned at the call (entry rsp is 8 mod 16); rcx, untouched, is recount_pre's
   argument -- the block being recounted. */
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

/* Call after fl26_join_install. 0 hooked (or already), 2 the recount's prologue differs, 3/4
   alloc/protect failed, -1 not installed. The hook goes in whatever the module order: each
   pass checks that fl26reg128's bytes are live and does nothing when they are not (fl26reg128
   may be listed after fl26joindll in sider.ini). Repairs once right away as well. */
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
       reg_rows(), reg128_live() ? "live" : "not live yet", n);
  return 0;
}

/* called by fl26swiss once a game day (its games log, after lhview gave the annual table back): never at load time,
   when the game's tables are not there yet (11:12 21/11: called from the log drain, the game hung before its window) */
__declspec(dllexport) void fl26_join_ext_snap(void) { ext_snap(); }
__declspec(dllexport) int fl26_join_log(char* out, int cap)
{
  int n = g_log_len; if (n > cap - 1) n = cap - 1; if (n < 0) n = 0;
  memcpy(out, g_log, n); out[n] = 0;
  if (n < g_log_len) { memmove(g_log, g_log + n, g_log_len - n); g_log_len -= n; } else g_log_len = 0;
  return n;
}

/* the eight counters described at g_stat */
__declspec(dllexport) void fl26_join_stats(uint32_t* out8)
{
  for (int i = 0; i < 8; i++) out8[i] = g_stat[i];
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID r) { (void)h;(void)reason;(void)r; return TRUE; }
