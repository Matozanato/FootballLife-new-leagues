/* The trophy ceremony's tournament map (fl26swiss.c, fl26_swiss_tmap): the world file's
   `tmap <reg> <tournament> [noleg0]` records, without the game.

     zig cc -O2 -fno-sanitize=undefined test_ceremony.c -o test_ceremony.exe && test_ceremony.exe

   (tools/test_ceremony.py builds and runs it, on Linux and macOS with tools/native/hosttest.) Exit
   code 1 on any failure. The cases: the records taken, a regulation named twice, a regulation
   outside 1..1023 and a tournament that is none (0, 217 and up) left out; no limit of 16 any more
   (03.12.2026: every final of a world, the GigaPack's ~290) -- 1023 regulations all taken; the
   handler answers each regulation's tournament whatever the stage bits of the key, and 217 ("no
   tournament") for any other; no hook without the game (g_base 0). On Windows also the hook itself:
   tmap_install on a stand-in of the exe's function (its first eight bytes, then "answer key +
   0x1000"), called through its patched entry -- ours answer their tournament, every other key goes
   on into the function with cx as it came. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>

int rcal_test_today(void) { return 100; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }     /* since 0.4.0 (B329) */
int rcal_test_round(uint16_t id) { (void)id; return -1; }
int state_test_date(void) { return 2026 * 365 + 100; }
uint32_t state_test_user(void) { return 0x45ed8006u; }
const char* state_test_path(void) { return "fl26swiss-test-ceremony-none.bin"; }

static int fails = 0;
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}

#ifdef _WIN32
typedef uint32_t (*tmap_fn)(uint16_t key);
/* the exe's function as the hook finds it: mov [rsp+8],rbx; mov [rsp+0x10],rsi; then a body of
   our own that answers key + 0x1000 (movzx eax,cx; add eax,0x1000; ret) -- what the key was when
   it got there */
static const unsigned char STAND_IN[] = { 0x48, 0x89, 0x5c, 0x24, 0x08,  0x48, 0x89, 0x74, 0x24, 0x10,
                                          0x0f, 0xb7, 0xc1,  0x05, 0x00, 0x10, 0x00, 0x00,  0xc3 };
static void hook_case(void)
{
  printf("the hook (tmap_install on a stand-in)\n");
  unsigned char* f = 0;
  /* high enough that near_alloc's pages below the "exe base" (f - TMAP_RVA) exist */
  for (uint64_t a = 0x7e0000000ULL; !f && a < 0x7f0000000ULL; a += 0x1000000ULL)
    f = VirtualAlloc((void*)(uintptr_t)a, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!f) { expect(0, "a page for the stand-in"); return; }
  memcpy(f, STAND_IN, sizeof STAND_IN);
  tmap_fn fn = (tmap_fn)(void*)f;
  expect(fn(622) == 622 + 0x1000, "the stand-in before the hook: key + 0x1000");
  uint16_t v[] = { 622, 30, 0,   628, 31, 0,   1023, 30, 0 };
  fl26_swiss_tmap(v, 3);
  int r = tmap_install((uint64_t)(uintptr_t)f - TMAP_RVA);
  expect(r == 0 && f[0] == 0xe9, "installed: a jump at the function's entry");
  expect(fn(622) == 30 && fn(628) == 31 && fn(1023) == 30, "622 -> 30, 628 -> 31, 1023 -> 30");
  expect(fn(622 | (5u << 10)) == 30, "622 at stage 5: 30");
  expect(fn(621) == 621 + 0x1000 && fn(10) == 10 + 0x1000 && fn(0) == 0x1000,
         "621, 10 and 0: on into the exe's function, the key as it came");
  expect(fn((uint16_t)(1 | (3u << 10))) == (1 | (3u << 10)) + 0x1000, "key 1 | 3 << 10: on, stage bits kept");
  unsigned char bad[sizeof STAND_IN];
  memcpy(bad, STAND_IN, sizeof bad); bad[1] = 0x8b;
  expect(tmap_install((uint64_t)(uintptr_t)bad - TMAP_RVA) == 2, "another function at the address: 2, nothing written");
  memset(g_tmap_tid, 0, sizeof g_tmap_tid);
  expect(fn(622) == 622 + 0x1000, "table emptied: 622 goes on into the exe as well");
}
#endif

int main(void)
{
  printf("fl26_swiss_tmap\n");
  uint16_t v[] = { 255, 30, 0,   261, 30, 0,   263, 30, TMAP_NOLEG0,   255, 31, 0,   1500, 30, 0,
                   270, 0, 0,   271, 217, 0,   628, 31, 0 };
  int got = fl26_swiss_tmap(v, 8);
  expect(got == 0 && g_ntmap == 4, "four taken; 255 again, 1500, tournaments 0 and 217 left out (no hook without the game)");
  expect(g_tmap_tid[263] == 30 && g_tmap_fl[263] == TMAP_NOLEG0, "263 keeps its noleg0");
  expect(g_tmap_tid[255] == 30 && g_tmap_fl[255] == 0, "255 keeps its first tournament, 30");
  expect(!g_tmap_live, "no hook: g_base is 0");

  printf("tmap_handler\n");
  expect(tmap_handler(255, 0) == 30 && tmap_handler(261 | (3u << 10), 0) == 30, "255 and 261 (stage 3): tournament 30");
  expect(tmap_handler(628, 0) == 31, "628 (a super cup): tournament 31");
  expect(tmap_handler(256, 0) == 0xd9 && tmap_handler(11, 0) == 0xd9, "256 and 11: no tournament (217)");
  for (int i = 0; i < 5; i++) tmap_handler(255, 0);
  expect(g_tmap_logn[255] == 2 && g_tmap_logn[628] == 1 && g_tmap_logn[256] == 0,
         "the log: two questions of each regulation (255 asked six times, 628 once, 256 not ours)");

  printf("no limit of 16\n");
  static uint16_t w[3 * 1023];
  for (int i = 0; i < 1023; i++) { w[3 * i] = (uint16_t)(1 + i); w[3 * i + 1] = (uint16_t)(30 + (i & 1)); w[3 * i + 2] = 0; }
  fl26_swiss_tmap(w, 1023);
  expect(g_ntmap == 1023, "1023 regulations taken");
  expect(tmap_handler(16, 0) == 31 && tmap_handler(17, 0) == 30 && tmap_handler(300, 0) == 31
         && tmap_handler(1023 | (2u << 10), 0) == 30, "the 16th, 17th, 300th and 1023rd answer theirs");
  fl26_swiss_tmap(v, 3);
  expect(g_ntmap == 3 && tmap_handler(300, 0) == 0xd9, "a second call starts again: 300 is gone");

#ifdef _WIN32
  hook_case();
#endif
  printf(fails ? "%d check(s) FAILED\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
