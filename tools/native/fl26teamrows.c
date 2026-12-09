/* fl26teamrows -- more than 16384 team records.
 *
 * A club value is team id << 14 | row, and a career numbers the rows of its team array.
 * Past 16384 records the rows repeat. The id still tells the clubs apart, so only the three
 * places that turn a row into a record have to look 16384 records further on:
 *   0x1414b8520  binary search of the array by (row, id)
 *   0x1414bb580  club -> record; in mode 2 it takes array[row] without looking at the id
 *   0x1414bca80  club -> record; in mode 2 it takes array[row] and checks the id
 * Offsets, count and cap are read off the live code, where the caps patch set moves them.
 */
#include <stdint.h>
#include <string.h>
#include <windows.h>

#define STRIDE    0x690u
#define ROWS      0x4000u
#define ROW_MASK  0x3fffu

typedef unsigned char* (*lookup_fn)(unsigned char* db, uint32_t club);

static lookup_fn g_orig580, g_origca80;
static uint32_t g_arr_off, g_count_off, g_mode_off, g_cap;

static uint32_t value_at(const unsigned char* p) { return *(const uint32_t*)p; }

static unsigned char* probe(unsigned char* arr, size_t n, uint32_t club)
{
  for (size_t i = club & ROW_MASK; i < n; i += ROWS)
    if (value_at(arr + i * STRIDE) == club) return arr + i * STRIDE;
  return 0;
}

unsigned char* fl26_rows_find(unsigned char* first, unsigned char* last, const uint32_t* key)
{
  if (last <= first) return first;
  uint32_t k = *key, row = k & ROW_MASK, tag = k & ~ROW_MASK;
  size_t n = (size_t)(last - first) / STRIDE, lo = 0, len = n;
  while (len > 0) {
    size_t half = len / 2;
    uint32_t v = value_at(first + (lo + half) * STRIDE);
    uint32_t vrow = v & ROW_MASK;
    if (vrow < row || (vrow == row && (v & ~ROW_MASK) < tag)) { lo += half + 1; len -= half + 1; }
    else len = half;
  }
  if (lo < n && value_at(first + lo * STRIDE) == k) return first + lo * STRIDE;
  unsigned char* p = probe(first, n, k);
  return p ? p : last;
}

static size_t team_count(const unsigned char* db)
{
  uint32_t n = *(const uint32_t*)(db + g_count_off);
  return n <= g_cap ? n : g_cap;
}

static int reserved_row(uint32_t club) { uint32_t r = club & ROW_MASK; return r == 0x3ffd || r == 0x3ffe; }

static unsigned char* far_record(unsigned char* db, uint32_t club)
{
  size_t n = team_count(db);
  if (n <= 0x3ffd || !(club >> 14)) return 0;
  return probe(db + g_arr_off, n, club);
}

static unsigned char* hook580(unsigned char* db, uint32_t club)
{
  if (reserved_row(club)) {
    unsigned char* p = far_record(db, club);
    if (p) return p;
  } else if (*(const uint32_t*)(db + g_mode_off) == 2 && team_count(db) > ROWS) {
    uint32_t row = club & ROW_MASK;
    if (value_at(db + g_arr_off + (size_t)row * STRIDE) >> 14 != club >> 14) {
      unsigned char* p = far_record(db, club);
      if (p) return p;
    }
  }
  return g_orig580(db, club);
}

static unsigned char* hookca80(unsigned char* db, uint32_t club)
{
  if (reserved_row(club)) {
    unsigned char* p = far_record(db, club);
    if (p) return p;
  }
  unsigned char* p = g_origca80(db, club);
  if (!p && *(const uint32_t*)(db + g_mode_off) == 2) p = far_record(db, club);
  return p;
}

static void write_jump(unsigned char* at, const void* to)
{
  static const unsigned char op[6] = { 0xff, 0x25, 0, 0, 0, 0 };
  uint64_t a = (uint64_t)(uintptr_t)to;
  memcpy(at, op, 6);
  memcpy(at + 6, &a, 8);
}

static int redirect(unsigned char* target, const void* to)
{
  DWORD old;
  if (!VirtualProtect(target, 14, PAGE_EXECUTE_READWRITE, &old)) return 0;
  write_jump(target, to);
  VirtualProtect(target, 14, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, 14);
  return 1;
}

static void* keep_original(unsigned char* target, size_t stolen)
{
  unsigned char* t = (unsigned char*)VirtualAlloc(0, 64, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!t) return 0;
  memcpy(t, target, stolen);
  write_jump(t + stolen, target + stolen);
  FlushInstructionCache(GetCurrentProcess(), t, 64);
  return t;
}

static const unsigned char HEAD580[15] = { 0x89,0x54,0x24,0x10, 0x53, 0x48,0x83,0xec,0x20, 0x48,0x8b,0xd9, 0x44,0x8b,0xc2 };
static const unsigned char HEADCA80[14] = { 0x48,0x89,0x5c,0x24,0x08, 0x89,0x54,0x24,0x10, 0x57, 0x48,0x83,0xec,0x20 };
static const unsigned char HEADFIND[14] = { 0x40,0x55, 0x57, 0x48,0x83,0xec,0x28, 0x48,0x2b,0xd1, 0x48,0xb8,0x05,0x4e };

/* base = the exe's load address (0x140000000). 0 = installed, else the check that failed. */
__declspec(dllexport) int fl26_teamrows_install(uint64_t base)
{
  unsigned char* find = (unsigned char*)(uintptr_t)(base + 0x14b8520);
  unsigned char* f580 = (unsigned char*)(uintptr_t)(base + 0x14bb580);
  unsigned char* fca80 = (unsigned char*)(uintptr_t)(base + 0x14bca80);
  const unsigned char* mode = f580 + 0x43;
  const unsigned char* cap = f580 + 0x4c;
  const unsigned char* arr = f580 + 0x62;
  const unsigned char* count = f580 + 0x7a;
  if (memcmp(f580, HEAD580, sizeof HEAD580)) return 1;
  if (memcmp(fca80, HEADCA80, sizeof HEADCA80)) return 2;
  if (memcmp(find, HEADFIND, sizeof HEADFIND)) return 3;
  if (mode[0] != 0x83 || mode[1] != 0xbb || cap[0] != 0x81 || cap[1] != 0xf9) return 4;
  if (arr[0] != 0x48 || arr[1] != 0x05 || count[0] != 0x8b || count[1] != 0x83) return 5;
  memcpy(&g_mode_off, mode + 2, 4);
  memcpy(&g_cap, cap + 2, 4);
  memcpy(&g_arr_off, arr + 2, 4);
  memcpy(&g_count_off, count + 2, 4);
  g_orig580 = (lookup_fn)keep_original(f580, sizeof HEAD580);
  g_origca80 = (lookup_fn)keep_original(fca80, sizeof HEADCA80);
  if (!g_orig580 || !g_origca80) return 6;
  if (!redirect(find, (const void*)fl26_rows_find)) return 7;
  if (!redirect(f580, (const void*)hook580)) return 8;
  if (!redirect(fca80, (const void*)hookca80)) return 9;
  return 0;
}

__declspec(dllexport) void fl26_teamrows_layout(uint32_t* out)
{
  out[0] = g_arr_off; out[1] = g_count_off; out[2] = g_mode_off; out[3] = g_cap;
}
