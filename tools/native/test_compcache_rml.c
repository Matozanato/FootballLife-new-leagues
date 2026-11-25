/* fl26compcache's two Forward Time fixes from the Real Master League team, against the game's own
 * code: the sections of FL_2027.exe are mapped at the exe's own base (0x140000000) and the game's
 * functions run for real on made-up tables -- the original and the patched one on the same tables,
 * every answer compared.
 *
 *   #1 0x1414bb650 ResolveManagedTeamSlot: the game's code (the stub past our jump) against the
 *      entry with our jump (slot_of), every mode and flag, team tables with no team of type 1, one,
 *      a few, every type, and more than T1_MAX of type 1, null keys, more teams than the cap (the
 *      overflow record), the layout fl26caps leaves (the fields moved after the install, as when
 *      fl26caps loads later), and the GigaPack 1.0 table (5225 teams, the 143 national teams from
 *      index 5080) with the national teams' pad, key and type changed under a fresh list.
 *   #2 0x141508b40 retirement-match check: the whole function before and after the cave, players
 *      with and without the "will retire" flag (0, 1, 22, 23, 24 ... of them), null players, free
 *      agents, the overflow record, a managed squad with a flagged player.  0x1415773e0 (calendar
 *      class, through the league of a team) is a C stand-in that counts its calls.
 *   Install: the bytes another mod's patch (the RML DLL's jumps) or another code leaves are refused
 *   and nothing is written; fl26caps' fields are allowed.
 *
 *     zig cc -target x86_64-windows-gnu -O1 -o test_compcache_rml.exe test_compcache_rml.c
 *     test_compcache_rml.exe <FL_2027.exe>     -> "... 0 differences", exit 0
 *
 * tools/test_compcache_rml.py builds and runs it.
 */
#include "fl26compcache.c"
#include <stdlib.h>
#include <stddef.h>

#define IMG     0x140000000ULL
#define SPAN    0x3d14000ULL             /* .trace, .rdata, .data (the code and the globals used) */
#define VA(x)   ((uint8_t*)(uintptr_t)(x))

/* the career block as the exe has it (fl26caps not loaded) */
#define D_PCOUNT  0xd0bce8
#define D_TCOUNT  0xd0bcec
#define D_TEAMS   0xadf4bc
#define D_TOVF    0xd0b0ec
#define D_POVF    0x184c3bc
#define D_QUICK   0x1798ab0
#define D_MODE    0x183789c
#define DB_SIZE   0x1850000
#define T_CAP     0x2ee
#define P_CAP     0x7531
#define P_REC     0x17c

#define G_OWNER   0x143705e10            /* 0x1414b6a60 returns it; its +0x48 is the block */
#define G_TNULL   0x14351ae44            /* the null team key */
#define CLASS_FN  0x1415773e0

static uint8_t* db;
static struct { uint8_t pad[0x48]; uint8_t* base; } owner;
static uint64_t rs = 0x9e3779b97f4a7c15ULL;
static uint32_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (uint32_t)(rs >> 11); }
static int diffs, checks;
#define CHECK(c, ...) do { checks++; if (!(c)) { diffs++; if (diffs < 30) { printf("DIFF %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } } while (0)

static int map_exe(const char* path)
{
  FILE* f = fopen(path, "rb");
  if (!f) return 0;
  IMAGE_DOS_HEADER dos; IMAGE_NT_HEADERS64 nt; IMAGE_SECTION_HEADER sh[96];
  if (fread(&dos, sizeof dos, 1, f) != 1) return 0;
  fseek(f, dos.e_lfanew, SEEK_SET);
  if (fread(&nt, sizeof nt, 1, f) != 1 || nt.OptionalHeader.ImageBase != IMG) return 0;
  int ns = nt.FileHeader.NumberOfSections;
  if (ns > 96) return 0;
  fseek(f, dos.e_lfanew + offsetof(IMAGE_NT_HEADERS64, OptionalHeader) + nt.FileHeader.SizeOfOptionalHeader, SEEK_SET);
  if (fread(sh, sizeof sh[0], ns, f) != (size_t)ns) return 0;
  uint8_t* m = VirtualAlloc((void*)(uintptr_t)IMG, SPAN, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
  if (m != VA(IMG)) { printf("cannot map at 0x140000000 (%p)\n", m); return -1; }
  for (int i = 0; i < ns; i++) {
    uint64_t va = sh[i].VirtualAddress, vs = sh[i].Misc.VirtualSize, raw = sh[i].SizeOfRawData;
    if (va + (vs > raw ? vs : raw) > SPAN) continue;
    fseek(f, sh[i].PointerToRawData, SEEK_SET);
    if (fread(m + va, 1, raw < vs ? raw : vs, f) != (raw < vs ? raw : vs)) return 0;
  }
  fclose(f);
  return 1;
}

static uint32_t tnull(void) { return *(uint32_t*)VA(G_TNULL); }
static uint32_t tkey(uint32_t idx) { return ((1 + rnd() % 0x3ffe0) << 14) | (idx & 0x3fff); }

/* ---- #1 ---- */
static int32_t L_QUICK = D_QUICK, L_COUNT = D_TCOUNT, L_TEAMS = D_TEAMS, L_OVF = D_TOVF;
static uint32_t L_CAP = T_CAP;

static uint8_t* team_at(uint32_t i) { return db + L_TEAMS + (uint64_t)i * TEAM_REC; }
static void put_team(uint8_t* r, uint32_t key, uint8_t flag, uint32_t type)
{
  *(uint32_t*)r = key; r[0x41d] = flag;
  *(uint32_t*)(r + 0x420) = (rnd() & ~(7u << 26)) | (type << 26);
}

static uint32_t pick_type(int kind)
{
  static const uint32_t no1[4] = { 0, 2, 3, 5 };
  if (kind == 0) return no1[rnd() % 4];
  if (kind == 1) return rnd() % 200 == 0 ? 1 : no1[rnd() % 4];
  if (kind == 3) return no1[rnd() % 4];          /* one of type 1: placed by slot_world */
  if (kind == 4) return 1;                       /* every team */
  return rnd() % 8;
}
static uint8_t pick_flag(void) { static const uint8_t f[5] = { 0, 1, 2, 0xff, 7 }; return f[rnd() % 5]; }

static void slot_world(int kind)
{
  static const uint32_t counts[9] = { 0, 1, 2, 40, 0, 0, 0, 0, 0 };
  uint32_t c = rnd() % 9;
  uint32_t count = c < 4 ? counts[c] : c == 4 ? L_CAP - 1 : c == 5 ? L_CAP : c == 6 ? L_CAP + 1 : c == 7 ? L_CAP + 10 : 1 + rnd() % L_CAP;
  *(uint32_t*)(db + L_COUNT) = count;
  for (uint32_t i = 0; i < L_CAP; i++)
    put_team(team_at(i), rnd() % 10 == 0 ? tnull() : tkey(i), pick_flag(), pick_type(kind));
  put_team(db + L_OVF, rnd() % 3 == 0 ? tnull() : tkey(0x2ef), pick_flag(), pick_type(kind));
  if (kind == 3) {                               /* exactly one team of type 1, anywhere (the overflow record too) */
    uint32_t i = rnd() % (L_CAP + 1);
    uint8_t* r = i < L_CAP ? team_at(i) : db + L_OVF;
    *(uint32_t*)(r + 0x420) = (*(uint32_t*)(r + 0x420) & ~(7u << 26)) | (1u << 26);
  }
  *(uint32_t*)(db + L_QUICK) =rnd() % 2 ? tnull() : tkey(rnd() % L_CAP);
  *(uint32_t*)(db + L_QUICK + 4) = rnd() % 2 ? tnull() : tkey(rnd() % L_CAP);
  g_t1_db = 0;                                   /* a new table: the look is not 250 ms old */
}

static uint64_t q_all, q_mode1_null;
static void slot_ask(int32_t mode, uint8_t flag, const char* what)
{
  uint32_t a[3] = { 0x11111111, 0xdeadbeef, 0x22222222 }, b[3] = { 0x11111111, 0xdeadbeef, 0x22222222 };
  uint8_t f1 = flag, f2 = flag; int32_t m1 = mode, m2 = mode;
  uint32_t* ra = g_slot_game(db, &a[1], &f1, &m1);
  uint32_t* rb = ((slot_fn_t)(uintptr_t)(IMG + SLOT_FN))(db, &b[1], &f2, &m2);
  q_all++;
  if (mode == 1 && a[1] == tnull()) q_mode1_null++;
  CHECK(a[1] == b[1] && ra == &a[1] && rb == &b[1] && a[0] == b[0] && a[2] == b[2] && f1 == f2 && m1 == m2,
        "%s: mode %d flag %u: game %08x, patched %08x", what, mode, flag, a[1], b[1]);
}

static void slot_round(int worlds, int kind, const char* what)
{
  static const int32_t modes[8] = { -1, 0, 1, 2, 3, 4, 7, 1 };
  static const uint8_t flags[6] = { 0, 1, 2, 3, 7, 0xff };
  for (int w = 0; w < worlds; w++) {
    slot_world(kind);
    for (int m = 0; m < 8; m++) for (int k = 0; k < 6; k++) slot_ask(modes[m], flags[k], what);
  }
}

/* the fields fl26caps moves, written as it writes them (after the install: read at each call) */
static void slot_layout(int32_t quick, int32_t count, uint32_t cap, int32_t ovf, int32_t teams)
{
  *(int32_t*)VA(IMG + SLOT_QUICK + 3) = quick; *(int32_t*)VA(IMG + 0x14bb6c9 + 3) = quick;
  *(int32_t*)VA(IMG + SLOT_COUNT + 3) = count; *(int32_t*)VA(IMG + SLOT_COUNT2 + 3) = count;
  *(uint32_t*)VA(IMG + SLOT_CAP + 2) = cap;
  *(int32_t*)VA(IMG + SLOT_OVF + 3) = ovf; *(int32_t*)VA(IMG + SLOT_TEAMS + 3) = teams;
  L_QUICK = quick; L_COUNT = count; L_CAP = cap; L_OVF = ovf; L_TEAMS = teams;
}

/* ---- #2 ---- */
static uint64_t class_calls;
static uint8_t t_class(uint32_t team) { class_calls++; return (uint8_t)((team * 2654435761u) >> 30); }

static uint8_t* player(uint32_t i) { return i < P_CAP ? db + (uint64_t)i * P_REC : db + D_POVF; }
static uint64_t pkey(uint32_t i) { return ((uint64_t)(1 + rnd() % 100000) << 32) | (i & 0xffff); }

static void fw_world(void)
{
  static const uint32_t counts[7] = { 0, 1, 100, 5000, P_CAP, P_CAP + 4, 20000 };
  static const uint32_t nflags[8] = { 0, 1, 5, 22, 23, 24, 60, 0 };
  uint32_t count = counts[rnd() % 7], live = count < P_CAP ? count : P_CAP;
  *(uint32_t*)(db + D_PCOUNT) = count;
  *(uint32_t*)(db + D_MODE) = 2;
  memset(db, 0, (uint64_t)P_CAP * P_REC);
  for (uint32_t i = 0; i <= live; i++) {
    uint8_t* r = i < live ? player(i) : db + D_POVF;
    *(uint64_t*)(r + 0x2c) = rnd() % 20 == 0 ? 0 : pkey(i);
    *(uint32_t*)(r + 0x12c) = rnd() % 3 == 0 ? tnull() : tkey(rnd() % 12);
    *(uint32_t*)(r + 0x13c) = (rnd() & ~(1u << 26) & ~0xfu) | (rnd() % 5);
  }
  uint32_t nf = nflags[rnd() % 8];
  for (uint32_t k = 0; k < nf && live; k++) *(uint32_t*)(player(rnd() % live) + 0x13c) |= 1u << 26;
  if (count > P_CAP && rnd() % 4 == 0) *(uint32_t*)(db + D_POVF + 0x13c) |= 1u << 26;
  /* teams: 12, the user's (flag 0, type 0) most of the time */
  *(uint32_t*)(db + D_TCOUNT) = 12;
  for (uint32_t i = 0; i < 12; i++) put_team(db + D_TEAMS + (uint64_t)i * TEAM_REC, tkey(i), 0xff, rnd() % 3);
  put_team(db + D_TOVF, tnull(), 0xff, 0);
  *(uint16_t*)(db + D_TOVF + 0x426) = 0;
  if (rnd() % 5) {
    uint8_t* u = db + D_TEAMS + (uint64_t)(rnd() % 12) * TEAM_REC;
    u[0x41d] = 0; *(uint32_t*)(u + 0x420) &= ~(7u << 26);
    uint32_t n = rnd() % 5;
    *(uint16_t*)(u + 0x426) = (uint16_t)((rnd() & 0xff80) | n);
    for (uint32_t s = 0; s < n; s++) {
      uint32_t i = live ? rnd() % live : 0;
      *(uint64_t*)(u + 0x14c + s * 8) = rnd() % 6 == 0 || !live ? 0 : *(uint64_t*)(player(i) + 0x2c);
      if (live && rnd() % 8 == 0) *(uint32_t*)(player(i) + 0x13c) |= 1u << 26;
    }
  }
}

#define FW_WORLDS 160
static uint8_t fw_ans[FW_WORLDS];

static uint64_t fw_round(int patched)
{
  uint64_t calls = 0;
  rs = 0x1234567887654321ULL;                   /* the same worlds both times */
  for (int w = 0; w < FW_WORLDS; w++) {
    fw_world();
    uint64_t c0 = class_calls;
    uint8_t a = ((uint8_t (*)(void))(uintptr_t)(IMG + FW_FN))();
    calls += class_calls - c0;
    if (!patched) fw_ans[w] = a;
    else CHECK(a == fw_ans[w], "retirement-match check, world %d: game %u, patched %u", w, fw_ans[w], a);
  }
  return calls;
}

int main(int argc, char** argv)
{
  if (argc < 2) { printf("usage: test_compcache_rml <FL_2027.exe>\n"); return 2; }
  int mr = map_exe(argv[1]);
  if (mr <= 0) { printf("could not map %s\n", argv[1]); return 2; }
  g_base = IMG;
  db = VirtualAlloc(0, DB_SIZE, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
  owner.base = db;
  *(void**)VA(G_OWNER) = &owner;
  {                                             /* 0x1415773e0 -> t_class: mov rax, imm64; jmp rax */
    uint8_t* p = VA(CLASS_FN);
    p[0] = 0x48; p[1] = 0xb8; *(uint64_t*)(p + 2) = (uint64_t)(uintptr_t)t_class; p[10] = 0xff; p[11] = 0xe0;
  }
  unsigned char* t = near_alloc(IMG);
  if (!t) { printf("no near page\n"); return 2; }
  memset(t, 0xcc, 0x1000);

  /* the bytes the RML team quotes */
  static const struct { uint64_t va; const char* hex; } RML[5] = {
    { 0x1414bb671, "4533f64c8be9" }, { 0x1414bb8f1, "488bc6488b4c2450" }, { 0x141508c9a, "4c8d44245844897c2458" },
    { 0x141508d02, "8b0d2c210102" }, { 0x141508c69, "488d3c30" } };
  for (int i = 0; i < 5; i++) {
    char h[64] = { 0 };
    for (size_t k = 0; k < strlen(RML[i].hex) / 2; k++) sprintf(h + 2 * k, "%02x", VA(RML[i].va)[k]);
    CHECK(!strcmp(h, RML[i].hex), "0x%llx: %s, the findings say %s", (unsigned long long)RML[i].va, h, RML[i].hex);
  }

  /* #2 before the cave: the game's answers */
  uint64_t calls_game = fw_round(0);

  /* install refusals: nothing is written */
  {
    uint8_t keep[0x300];
    memcpy(keep, VA(IMG + SLOT_FN), sizeof keep);
    memcpy(VA(IMG + SLOT_RML1), "\xe9\x00\x00\x00\x00\x90", 6);
    CHECK(slot_install(IMG, t + 160) == 5, "slot: the RML entry jump not refused");
    memcpy(VA(IMG + SLOT_RML1), keep + 0x21, 6);
    memcpy(VA(IMG + SLOT_RML2), "\xe9\x00\x00\x00\x00\x90\x90\x90", 8);
    CHECK(slot_install(IMG, t + 160) == 5, "slot: the RML exit jump not refused");
    memcpy(VA(IMG + SLOT_RML2), keep + 0x2a1, 8);
    VA(IMG + 0x14bb7b5)[0] = 2;                /* cmp edi, 3 -> 2: other code */
    CHECK(slot_install(IMG, t + 160) == 2, "slot: other code not refused");
    CHECK(!memcmp(keep, VA(IMG + SLOT_FN), 0x165) && !memcmp(keep + 0x166, VA(IMG + SLOT_FN + 0x166), 0x300 - 0x166),
          "slot: a refused install wrote");
    memcpy(VA(IMG + SLOT_FN), keep, sizeof keep);
    /* fl26caps' FL27 values (sider/fl26caps.fl27.lua): allowed */
    memcpy(VA(0x1414bb6b6), "\x49\x8d\x8d\x30\x52\x26\x04", 7); memcpy(VA(0x1414bb6c9), "\x49\x8d\x8d\x30\x52\x26\x04", 7);
    memcpy(VA(0x1414bb753), "\x81\xfd\x40\x1f\x00\x00", 6); memcpy(VA(0x1414bb766), "\x49\x8d\xb5\x70\x21\x94\x04", 7);
    memcpy(VA(0x1414bb75b), "\x49\x8d\xb5\xd0\x30\x6c\x0b", 7); memcpy(VA(0x1414bb746), "\x45\x39\xb5\xd0\x3c\x6c\x0b", 7);
    memcpy(VA(0x1414bb7f5), "\x41\x3b\xad\xd0\x3c\x6c\x0b", 7);
    static const uint32_t SM[7] = { 0x69, 0x7c, 0xf9, 0x105, 0x10e, 0x119, 0x1a8 };
    CHECK(masked_fnv(IMG + SLOT_FN, SLOT_LEN, SM, 7) == SLOT_FNV, "slot: fl26caps' fields not allowed");
    memcpy(VA(IMG + SLOT_FN), keep, sizeof keep);

    uint8_t fk[0x200];
    memcpy(fk, VA(IMG + FW_FN), sizeof fk);
    memcpy(VA(IMG + FW_SITE), "\xe9\x00\x00\x00\x00\x90\x90\x90\x90\x90", 10);
    CHECK(fw_install(IMG, t + 208, (volatile LONG64*)(t + 0x800)) == 5, "retirement: the RML jump not refused");
    memcpy(VA(IMG + FW_FN), fk, sizeof fk);
    VA(IMG + 0x1508cf4)[0] = 2;                /* test al, 1 -> 2: other code */
    CHECK(fw_install(IMG, t + 208, (volatile LONG64*)(t + 0x800)) == 2, "retirement: other code not refused");
    CHECK(!memcmp(fk, VA(IMG + FW_FN), 0x1b4) && !memcmp(fk + 0x1b5, VA(IMG + FW_FN + 0x1b5), sizeof fk - 0x1b5),
          "retirement: a refused install wrote");
    memcpy(VA(IMG + FW_FN), fk, sizeof fk);
    memcpy(VA(0x141508c33), "\x39\x9e\xcc\x3c\x6c\x0b", 6); memcpy(VA(0x141508c45), "\x81\xfb\x31\xbf\x02\x00", 6);
    memcpy(VA(0x141508c4d), "\xb8\x3c\x8b\x31\x04", 5); memcpy(VA(0x141508d0a), "\x3b\x9e\xcc\x3c\x6c\x0b", 6);
    static const uint32_t FM[4] = { 0xf5, 0x107, 0x10e, 0x1cc };
    CHECK(masked_fnv(IMG + FW_FN, FW_LEN, FM, 4) == FW_FNV, "retirement: fl26caps' fields not allowed");
    memcpy(VA(IMG + FW_FN), fk, sizeof fk);
  }

  /* the installs */
  int sr = slot_install(IMG, t + 160), fr = fw_install(IMG, t + 208, (volatile LONG64*)(t + 0x800));
  CHECK(sr == 0 && fr == 0, "install: slot %d, retirement %d", sr, fr);
  if (sr || fr) { printf("%d checks, %d differences\n", checks, diffs); return 1; }
  CHECK(slot_install(IMG, t + 160) == 2, "slot: installed twice");

  /* #2 with the cave: the same answers, fewer lookups */
  uint64_t calls_patched = fw_round(1);
  uint64_t looked = *(volatile LONG64*)(t + 0x800);
  CHECK(calls_patched < calls_game, "retirement: the lookups were not skipped (%llu, %llu)",
        (unsigned long long)calls_game, (unsigned long long)calls_patched);
  printf("retirement-match check: %d worlds, class lookups %llu by the game, %llu with the cave, %llu flagged players looked up\n",
         FW_WORLDS, (unsigned long long)calls_game, (unsigned long long)calls_patched, (unsigned long long)looked);

  /* #1 */
  rs = 0x0badc0ffee123457ULL;
  slot_round(60, 0, "no team of type 1");
  uint64_t fast0 = g_slot_fast;
  CHECK(fast0 > 0, "slot: mode 1 never answered without the walk");
  uint64_t fast1 = g_slot_fast;
  slot_round(60, 1, "a few of type 1");
  CHECK(g_slot_fast > fast1, "slot: a few of type 1 and mode 1 never answered without the walk");
  fast1 = g_slot_fast;
  slot_round(60, 3, "one of type 1");
  CHECK(g_slot_fast > fast1, "slot: one of type 1 and mode 1 never answered without the walk");
  fast1 = g_slot_fast;
  slot_round(60, 2, "every type");
  CHECK(g_slot_fast > fast1, "slot: every type and mode 1 never answered without the walk");

  /* a team turns type 1: seen at the next count change at once, or 250 ms after the last look */
  slot_world(0);
  *(uint32_t*)(db + L_QUICK + 4) = tnull();
  *(uint32_t*)(db + L_COUNT) = 40;
  slot_ask(1, 0, "before");
  put_team(team_at(39), tkey(39), 0, 1);
  *(uint32_t*)(db + L_COUNT) = 41;
  slot_ask(1, 0, "type 1 with the count changed");
  put_team(team_at(39), tkey(39), 0, 0);
  *(uint32_t*)(db + L_COUNT) = 40;
  slot_ask(1, 0, "back");
  put_team(team_at(5), tkey(5), 0, 1);
  Sleep(300);
  slot_ask(1, 0, "type 1, 300 ms later");
  CHECK(g_t1_seen == 1, "slot: the type 1 team was not noted (%ld)", (long)g_t1_seen);
  /* past the cap every index reads the overflow record: one of type 1 there counts */
  for (int k = 0; k < 4; k++) {
    slot_world(0);
    *(uint32_t*)(db + L_QUICK + 4) = tnull();
    *(uint32_t*)(db + L_COUNT) = L_CAP + 1 + k;
    put_team(db + L_OVF, tkey(0x2ef), (uint8_t)k, 1);
    uint32_t o = 0; uint8_t f = (uint8_t)k; int32_t m = 1;
    g_slot_game(db, &o, &f, &m);
    CHECK(o != tnull(), "slot: the overflow record of type 1 is not the game's answer");
    slot_ask(1, (uint8_t)k, "overflow record of type 1");
  }

  /* the layout fl26caps leaves, written after the install */
  slot_layout(0x1700000, 0x1710000, 2000, 0x1720000, 0x100);
  slot_round(25, 0, "caps layout, no type 1");
  slot_round(25, 2, "caps layout, every type");
  slot_round(25, 3, "caps layout, one of type 1");
  /* more than T1_MAX of type 1: every question to the game's walk */
  slot_round(10, 4, "caps layout, every team of type 1");
  for (int w = 0; w < 4; w++) {
    slot_world(4);
    *(uint32_t*)(db + L_COUNT) = L_CAP - w;
    *(uint32_t*)(db + L_QUICK + 4) = tnull();
    fast1 = g_slot_fast;
    for (int f = 0; f < 3; f++) slot_ask(1, (uint8_t)f, "caps layout, 2000 of type 1");
    CHECK(g_slot_fast == fast1 && g_t1_seen == T1_MAX + 1, "slot: more than %d of type 1 answered without the walk (%ld)",
          T1_MAX, (long)g_t1_seen);
  }

  /* the GigaPack 1.0 world as fl26compcache.log saw it (25.11.2026): 5225 teams, cap 8000, the 143
     national teams (type 1) from index 5080, World Selection (type 2), the user's club at the pad,
     nobody's national team -- then the national teams' fields change under a list less than 250 ms old */
  slot_layout(0x1700000, 0x1710000, 8000, 0x1720000, 0x100);
  {
    const uint32_t GP_COUNT = 5225, GP_NAT = 5080, GP_NATS = 143;
    *(uint32_t*)(db + L_COUNT) = GP_COUNT;
    for (uint32_t i = 0; i < L_CAP; i++)
      put_team(team_at(i), tkey(i), 0xff, i >= GP_NAT && i < GP_NAT + GP_NATS ? 1 : i == 600 ? 2 : 0);
    put_team(db + L_OVF, tnull(), 0xff, 0);
    team_at(1056)[0x41d] = 0;
    *(uint32_t*)(db + L_QUICK) = *(uint32_t*)team_at(1056);
    *(uint32_t*)(db + L_QUICK + 4) = tnull();
    g_t1_db = 0;
    for (int m = 0; m < 4; m++) for (int f = 0; f < 3; f++) slot_ask(m, (uint8_t)f, "GigaPack");
    CHECK(g_t1_seen == (LONG)GP_NATS, "slot: GigaPack, %ld teams of type 1 noted", (long)g_t1_seen);
    uint64_t f0 = g_slot_fast, found0 = g_slot_found;
    team_at(5100)[0x41d] = 0;                   /* a national team at the pad (Become a Legend) */
    slot_ask(1, 0, "GigaPack, national team 5100 at the pad");
    slot_ask(1, 1, "GigaPack, national team 5100 at the pad, pad 2");
    team_at(5090)[0x41d] = 0;
    slot_ask(1, 0, "GigaPack, 5090 and 5100 at the pad");
    *(uint32_t*)team_at(5090) = tnull();
    slot_ask(1, 0, "GigaPack, 5090 with the null key");
    *(uint32_t*)(team_at(5100) + 0x420) &= ~(7u << 26);
    slot_ask(1, 0, "GigaPack, 5100 no longer of type 1");
    *(uint32_t*)team_at(5090) = tkey(5090);
    slot_ask(1, 0, "GigaPack, 5090 back");
    team_at(5090)[0x41d] = 1;
    slot_ask(1, 0, "GigaPack, 5090 at pad 2");
    slot_ask(1, 1, "GigaPack, 5090 at pad 2, asked for pad 2");
    CHECK(g_slot_fast - f0 == 8 && g_slot_found - found0 == 5, "slot: GigaPack, %llu of 8 without the walk, %llu of 5 a team",
          (unsigned long long)(g_slot_fast - f0), (unsigned long long)(g_slot_found - found0));
    /* the time: the game's walk against the patched entry, mode 1 for pad 0, the null national key */
    LARGE_INTEGER fq, t0, t1, t2;
    QueryPerformanceFrequency(&fq);
    const int N = 20000;
    uint32_t o; uint8_t fl; int32_t md;
    QueryPerformanceCounter(&t0);
    for (int k = 0; k < N; k++) { fl = 0; md = 1; g_slot_game(db, &o, &fl, &md); }
    QueryPerformanceCounter(&t1);
    for (int k = 0; k < N; k++) { fl = 0; md = 1; ((slot_fn_t)(uintptr_t)(IMG + SLOT_FN))(db, &o, &fl, &md); }
    QueryPerformanceCounter(&t2);
    printf("managed team slot, GigaPack table: %d mode-1 questions, the game's walk %.1f ms, patched %.1f ms\n", N,
           (t1.QuadPart - t0.QuadPart) * 1000.0 / fq.QuadPart, (t2.QuadPart - t1.QuadPart) * 1000.0 / fq.QuadPart);
  }
  slot_layout(D_QUICK, D_TCOUNT, T_CAP, D_TOVF, D_TEAMS);

  printf("managed team slot: %llu questions compared, mode 1 with the null national team: %llu, %lld answered without the walk, "
         "the teams looked over %lld times\n", (unsigned long long)q_all, (unsigned long long)q_mode1_null,
         (long long)g_slot_fast, (long long)g_t1_scans);
  printf("%d checks, %d differences;\n", checks, diffs);
  return diffs ? 1 : 0;
}
