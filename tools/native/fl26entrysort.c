/* fl26entrysort -- clubs of different competitions no longer mix when ids pass 1023.
 *
 * Both readers of CompetitionEntry.bin (the census 0x1414f1480 and Select Team 0x1414f6e20)
 * sort {entry row*, u16 key} with 0x1414ecff0 and expect the rows of a competition to end up
 * together. The cidwide key is cid<<6 | (order-1) in 16 bits, so ids 270, 1294, 2318 and 3342
 * share a key and their rows interleave: Select Team then adds a youth side to a classics list.
 * This replaces that one sort (it has no other caller) with one that reads the whole id from the
 * row: club u32 +0, entry id u32 +4, cid low +8, order +9, cid high +0xb.
 *
 * The census also sorts the regulations (0x1414ed110, two callers, both in the census) by
 * cid<<20 | kind<<16 | id in 32 bits: ids 4096 apart share a key. That sort is replaced too,
 * reading the whole id from the regulation row (low +8, high +0x910).
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

typedef struct { const unsigned char* row; uint64_t rest; } Item;

static uint32_t key_of(const unsigned char* row)
{
  uint32_t cid = row[8] | (uint32_t)row[0xb] << 8;
  return cid << 16 | (uint16_t)(row[9] - 1);
}

static int by_key(const void* a, const void* b)
{
  const Item* x = (const Item*)a;
  const Item* y = (const Item*)b;
  uint32_t p = key_of(x->row), q = key_of(y->row);
  if (p != q) return p < q ? -1 : 1;
  return x->row < y->row ? -1 : x->row > y->row;
}

void fl26_entry_sort(Item* first, Item* last)
{
  if (last - first > 1) qsort(first, (size_t)(last - first), sizeof *first, by_key);
}

typedef struct { const unsigned char* row; uint32_t key; uint32_t pad; } RegItem;

static uint64_t reg_key(const RegItem* r)
{
  uint64_t cid = r->row[8] | (uint32_t)r->row[0x910] << 8;
  return cid << 20 | (r->key & 0xfffff);
}

static int by_reg(const void* a, const void* b)
{
  const RegItem* x = (const RegItem*)a;
  const RegItem* y = (const RegItem*)b;
  uint64_t p = reg_key(x), q = reg_key(y);
  if (p != q) return p < q ? -1 : 1;
  return x->row < y->row ? -1 : x->row > y->row;
}

void fl26_reg_sort(RegItem* first, RegItem* last)
{
  if (last - first > 1) qsort(first, (size_t)(last - first), sizeof *first, by_reg);
}

static const unsigned char HEAD[16] = { 0x48,0x89,0x5c,0x24,0x08, 0x48,0x89,0x6c,0x24,0x10, 0x48,0x89,0x74,0x24,0x18, 0x57 };

static int redirect(unsigned char* target, const void* to)
{
  unsigned char jump[14] = { 0xff, 0x25, 0, 0, 0, 0 };
  uint64_t a = (uint64_t)(uintptr_t)to;
  DWORD old;
  memcpy(jump + 6, &a, 8);
  if (!VirtualProtect(target, sizeof jump, PAGE_EXECUTE_READWRITE, &old)) return 0;
  memcpy(target, jump, sizeof jump);
  VirtualProtect(target, sizeof jump, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, sizeof jump);
  return 1;
}

/* base = the exe's load address (0x140000000). 0 = installed, 1 = other bytes there, 2 = no write */
__declspec(dllexport) int fl26_entrysort_install(uint64_t base)
{
  unsigned char* sort = (unsigned char*)(uintptr_t)(base + 0x14ecff0);
  unsigned char* regs = (unsigned char*)(uintptr_t)(base + 0x14ed110);
  if (memcmp(sort, HEAD, sizeof HEAD) || memcmp(regs, HEAD, sizeof HEAD)) return 1;
  if (!redirect(sort, (const void*)fl26_entry_sort)) return 2;
  return redirect(regs, (const void*)fl26_reg_sort) ? 0 : 3;
}
