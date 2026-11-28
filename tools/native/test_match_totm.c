/* Team of the Month (Coutinho, xlgyo 23.11.2026): fl26match's stub at 0x140fc1b59 (PL_TOTM_STUB)
 * run natively, entered the way the game's jmp enters it, on a made-up player array of 90000:
 *   - a word below 0xffff: the index is the word, pl_totm not asked;
 *   - the word 0xffff and an id the array has: that player's own index (past 65534 too);
 *   - the word 0xffff and an id nobody has, id 0, or an index past the candidates' bound: 0xffff,
 *     as the game did;
 *   - rax (the entry) and rcx, rdx, r8-r11 as they went in; rdi = index * 16 (the shl moved too).
 *
 *     zig cc -target x86_64-windows-gnu -O2 -o test_match_totm.exe test_match_totm.c
 *
 * tools/test_match_totm.py builds and runs it, and checks the site against the exe. */
#include "fl26match.c"
#include <stdio.h>
#include <stdlib.h>

#define N 90000u
static uint8_t none[8];
static uint64_t g_out[8];
static int fails;
static void expect(int ok, const char* what, unsigned long long v)
{
  printf("  %s  %s (%llu)\n", ok ? "ok  " : "FAIL", what, v);
  if (!ok) fails++;
}

typedef uint64_t (__attribute__((ms_abi)) *thunk_t)(uint64_t key);

int main(void)
{
  uint8_t* arr = calloc(N + 1, PL_REC);
  for (uint32_t i = 0; i < N; i++) {
    uint32_t id = 1000 + i * 2;
    *(uint16_t*)(arr + (size_t)i * PL_REC + 0x2c) = (uint16_t)(i >= 0xffff ? 0xffff : i);
    *(uint32_t*)(arr + (size_t)i * PL_REC + 0x30) = id;
  }
  g_pl_none = none; g_pl_cap = N; g_pl_arr = arr;
  static uint32_t bound = 0x2bf31;
  g_pl_totm_n = &bound;

  uint8_t* p = VirtualAlloc(0, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  uint8_t* stub = p + 0x110, *land = p + 0x400, *th = p + 0x600;
  memcpy(stub, PL_TOTM_STUB, sizeof PL_TOTM_STUB);
  *(uint64_t*)(stub + PL_TOTM_FN_AT) = (uint64_t)(uintptr_t)pl_totm;
  *(uint64_t*)(stub + PL_TOTM_BACK_AT) = (uint64_t)(uintptr_t)land;
  /* landing (the game's 0x140fc1b60): rax, rcx, rdx, r8-r11 out, then rdi as the answer */
  {
    static const unsigned char mv[7][3] = {{0x90,0x90,0x90}, {0x48,0x89,0xc8}, {0x48,0x89,0xd0}, {0x4c,0x89,0xc0},
                                           {0x4c,0x89,0xc8}, {0x4c,0x89,0xd0}, {0x4c,0x89,0xd8}};
    uint8_t* q = land;
    for (int r = 0; r < 7; r++) {
      memcpy(q, mv[r], 3); q += 3;
      *q++ = 0x48; *q++ = 0xa3; *(uint64_t*)q = (uint64_t)(uintptr_t)&g_out[r]; q += 8;   /* mov [abs], rax */
    }
    *q++ = 0x48; *q++ = 0x89; *q++ = 0xf8;     /* mov rax, rdi */
    *q++ = 0x5f; *q++ = 0xc3;                  /* pop rdi; ret */
  }
  /* thunk: push rdi (rsp 16-aligned, as in the game's body), rax = the key, known values, jmp stub */
  {
    uint8_t* q = th;
    *q++ = 0x57;
    *q++ = 0x48; *q++ = 0x89; *q++ = 0xc8;                                     /* mov rax, rcx */
    static const unsigned char ld[6][3] = {{0x48,0xc7,0xc1}, {0x48,0xc7,0xc2}, {0x49,0xc7,0xc0},
                                           {0x49,0xc7,0xc1}, {0x49,0xc7,0xc2}, {0x49,0xc7,0xc3}};
    for (int r = 0; r < 6; r++) { memcpy(q, ld[r], 3); q += 3; *(uint32_t*)q = 0x1111u * (r + 1); q += 4; }
    *q++ = 0xff; *q++ = 0x25; *(uint32_t*)q = 0; q += 4; *(uint64_t*)q = (uint64_t)(uintptr_t)stub; q += 8;
  }
  FlushInstructionCache(GetCurrentProcess(), p, 0x1000);
  thunk_t run = (thunk_t)(void*)th;

  struct { uint32_t word, id; uint32_t want; const char* what; int asked; } C[] = {
    {12, 1000 + 12 * 2, 12, "word 12: the word", 0},
    {0xfffe, 1000 + 0xfffe * 2, 0xfffe, "word 0xfffe: the word", 0},
    {0, 0, 0, "word 0, id 0: the word", 0},
    {0xffff, 1000 + 0xffff * 2, 0xffff, "the player at 65535 himself", 1},
    {0xffff, 1000 + 70000 * 2, 70000, "word 0xffff, the player at 70000: his own", 1},
    {0xffff, 1000 + (N - 1) * 2, N - 1, "word 0xffff, the last player: his own", 1},
    {0xffff, 1000 + 3 * 2, 3, "word 0xffff with the id of a player below 65535: that player", 1},
    {0xffff, 999, 0xffff, "word 0xffff, an id nobody has: 0xffff, as before", 1},
    {0xffff, 0, 0xffff, "word 0xffff, id 0: 0xffff, as before", 1},
  };
  for (unsigned k = 0; k < sizeof C / sizeof C[0]; k++) {
    LONG64 a = g_pl_totm[0] + g_pl_totm[1];
    uint64_t key = C[k].word | (uint64_t)0x4c << 16 | (uint64_t)C[k].id << 32;
    memset(g_out, 0, sizeof g_out);
    uint64_t rdi = run(key);
    int regs = g_out[0] == key;
    for (int r = 1; r < 7; r++) regs &= g_out[r] == 0x1111u * r;
    expect(rdi == (uint64_t)C[k].want << 4 && regs && (g_pl_totm[0] + g_pl_totm[1] - a) == C[k].asked,
           C[k].what, rdi >> 4);
  }
  bound = 0x7531;
  {
    uint64_t key = 0xffff | (uint64_t)(1000 + 70000 * 2) << 32;
    expect(run(key) == (uint64_t)0xffff << 4, "the candidates' bound still 30001 (no fl26caps): 0xffff", 0x7531);
    bound = 0x2bf31;
    g_pl_cap = 60000;
    expect(run(key) == (uint64_t)0xffff << 4, "past the players' cap: 0xffff", 60000);
    g_pl_cap = N;
    g_pl_arr = 0;
    expect(run(key) == (uint64_t)0xffff << 4, "no player array seen yet: 0xffff", 0);
    g_pl_arr = arr;
  }
  printf("found by id %lld, not found %lld\n", (long long)g_pl_totm[0], (long long)g_pl_totm[1]);
  printf(fails ? "%d check(s) FAILED\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
