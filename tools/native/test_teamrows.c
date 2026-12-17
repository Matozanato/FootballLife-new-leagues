/* zig cc -target x86_64-windows-gnu -O2 test_teamrows.c -o test_teamrows.exe */
#include <stdio.h>
#include <stdlib.h>
#include "fl26teamrows.c"

#define N 64000u
static int fails;
#define CHECK(c, what) do { if (!(c)) { printf("FAIL %s (line %d)\n", what, __LINE__); fails++; } } while (0)

static void put(unsigned char* arr, size_t i, uint32_t v) { *(uint32_t*)(arr + i * STRIDE) = v; }
static unsigned char* at(unsigned char* arr, size_t i) { return arr + i * STRIDE; }

/* the real prologue, then: mov rax, rcx ; add rsp, 0x20 ; pop <reg> ; ret */
static unsigned char* fake(const unsigned char* head, size_t n, unsigned char pop)
{
  unsigned char* f = VirtualAlloc(0, 64, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  const unsigned char tail[9] = { 0x48,0x89,0xc8, 0x48,0x83,0xc4,0x20, pop, 0xc3 };
  memcpy(f, head, n);
  memcpy(f + n, tail, sizeof tail);
  return f;
}
static unsigned char* absent(unsigned char* db, uint32_t club) { (void)db; (void)club; return 0; }
static unsigned char* mark(unsigned char* db, uint32_t club) { (void)club; return db + 7; }

int main(void)
{
  g_arr_off = 0x1000; g_count_off = 0; g_mode_off = 4; g_cap = N;
  unsigned char* db = calloc(1, g_arr_off + (size_t)g_cap * STRIDE);
  unsigned char* arr = db + g_arr_off;
  *(uint32_t*)db = N;

  /* loaded database: every row 0, sorted by id */
  for (uint32_t i = 0; i < N; i++) put(arr, i, (100 + i * 3) << 14);
  for (uint32_t i = 0; i < N; i += 7) {
    uint32_t k = (100 + i * 3) << 14;
    CHECK(fl26_rows_find(arr, at(arr, N), &k) == at(arr, i), "sorted by id");
  }
  uint32_t miss = 101u << 14;
  CHECK(fl26_rows_find(arr, at(arr, N), &miss) == at(arr, N), "missing id");

  /* career: row = position, repeating after 16384; ids in no order */
  for (uint32_t i = 0; i < N; i++) put(arr, i, ((200000 - i * 3) << 14) | (i & ROW_MASK));
  for (uint32_t i = 0; i < N; i++) {
    uint32_t k = value_at(at(arr, i));
    if (fl26_rows_find(arr, at(arr, N), &k) != at(arr, i)) { CHECK(0, "career find"); break; }
  }
  miss = (12345u << 14) | 5;
  CHECK(fl26_rows_find(arr, at(arr, N), &miss) == at(arr, N), "career miss");
  CHECK(fl26_rows_find(arr, arr, &miss) == arr, "empty array");

  g_orig580 = mark; g_origca80 = mark;
  *(uint32_t*)(db + g_mode_off) = 2;
  CHECK(hook580(db, value_at(at(arr, 20000))) == at(arr, 20000), "mode 2, high row");
  CHECK(hook580(db, value_at(at(arr, 100))) == db + 7, "mode 2, low row goes to the game");
  CHECK(hook580(db, value_at(at(arr, 16381))) == at(arr, 16381), "reserved row 3ffd");
  CHECK(hook580(db, value_at(at(arr, 16382))) == at(arr, 16382), "reserved row 3ffe");
  CHECK(hook580(db, value_at(at(arr, 50000))) == at(arr, 50000), "four blocks, row 50000");
  CHECK(fl26_rows_find(arr, at(arr, N), &(uint32_t){value_at(at(arr, 60000))}) == at(arr, 60000), "find in the fourth block");
  g_origca80 = absent;
  for (uint32_t i = ROWS; i < N; i++) {
    uint32_t h = value_at(at(arr, i));
    if (hook580(db, h) != at(arr, i) || hookca80(db, h) != at(arr, i)) {
      CHECK(0, "both lookups through last row"); break;
    }
  }
  CHECK(hookca80(db, value_at(at(arr, 16381))) == at(arr, 16381), "ca80 reserved row");

  *(uint32_t*)db = 900;   /* a world the size of the game's own: nothing changes */
  CHECK(hook580(db, value_at(at(arr, 20000))) == db + 7, "small world goes to the game");

  /* the trampoline runs the stolen prologue and returns into the rest of the function */
  unsigned char* a = fake(HEAD580, sizeof HEAD580, 0x5b);
  unsigned char* b = fake(HEADCA80, sizeof HEADCA80, 0x5f);
  lookup_fn oa = (lookup_fn)keep_original(a, sizeof HEAD580);
  lookup_fn ob = (lookup_fn)keep_original(b, sizeof HEADCA80);
  CHECK(redirect(a, (const void*)mark) && redirect(b, (const void*)mark), "redirect");
  CHECK(((lookup_fn)a)(db, 1) == db + 7, "entry now goes to the hook");
  CHECK(oa(db, 1) == db, "original 580 still runs");
  CHECK(ob(db, 1) == db, "original ca80 still runs");

  printf(fails ? "%d failure(s)\n" : "all passed\n", fails);
  return fails != 0;
}
