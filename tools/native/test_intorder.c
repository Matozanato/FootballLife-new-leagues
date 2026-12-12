/* Exercise the actual selector sorter and Ready installation on a synthetic menu and image. */
#include "fl26swiss.c"
#include <assert.h>

static uint32_t region = 1;
static int ready_calls;
static char* owned_key;
static unsigned assigned, consumed;
static uint64_t original_ready(void* self) { (void)self; assert(region == 1); ready_calls++; return 91; }
static void inactive(void* self) { (void)self; }
static void* assign_category(void* key, const char* text, size_t len)
{
  assert(!owned_key && *(size_t*)((char*)key + 16) == 0 && *(size_t*)((char*)key + 24) == 15);
  owned_key = malloc(len + 1);
  assert(owned_key);
  memcpy(owned_key, text, len + 1);
  *(char**)key = owned_key;
  *(size_t*)((char*)key + 16) = len;
  *(size_t*)((char*)key + 24) = 31;
  assigned++;
  return key;
}
static void consume_key(void* key)
{
  assert(owned_key && *(char**)key == owned_key && !strcmp(owned_key, LV_CATEGORY_KEY));
  free(owned_key);
  owned_key = NULL;
  memset(key, 0, 32);
  *(size_t*)((char*)key + 24) = 15;
  consumed++;
}
static unsigned char read_category(void* self, void* key, uint32_t* out)
{
  (void)self;
  consume_key(key);
  *out = region;
  region = 0;
  return *out != 0;
}
static void set_category(void* self, void* key, uint32_t value)
{
  (void)self;
  assert(!region);
  consume_key(key);
  region = value;
}
static unsigned char* owner(void)
{
  static unsigned char data[0x50];
  *(void**)(data + 0x48) = data;
  return data;
}
static unsigned char* record(void* data, uint16_t rid)
{
  static unsigned char rec[0x84];
  assert(data);
  *(uint32_t*)(rec + 0x80) = rid + 100;
  return rec;
}
static void thunk(uint64_t rva, uintptr_t fn)
{
  unsigned char* p = (unsigned char*)(uintptr_t)(g_base + rva);
  p[0] = 0x48; p[1] = 0xb8;
  memcpy(p + 2, &fn, sizeof fn);
  p[10] = 0xff; p[11] = 0xe0;
}
int main(void)
{
  g_base = (uintptr_t)VirtualAlloc(NULL, LV_CATEGORY_KEY_RVA + 0x1000, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
  assert(g_base);
  memcpy((void*)(uintptr_t)(g_base + LV_CATEGORY_KEY_RVA), LV_CATEGORY_KEY, sizeof LV_CATEGORY_KEY);
  thunk(LV_CATEGORY_RVA, (uintptr_t)read_category);
  thunk(LV_CATEGORY_SET_RVA, (uintptr_t)set_category);
  thunk(LTAB_SASSIGN, (uintptr_t)assign_category);
  thunk(0xb08b70, (uintptr_t)original_ready);
  thunk(OWNER_RVA, (uintptr_t)owner);
  thunk(FINDREC_RVA, (uintptr_t)record);
  uintptr_t* slot = (uintptr_t*)(g_base + LV_VT_RVA + LV_READY);
  *slot = g_base + 0xb08b70;
  assert(lv_install_ready() && lv_install_ready() && *slot == (uintptr_t)lv_ready && !g_nlve);

  struct { uint64_t pad[18]; lv_choice_t *b, *e; } menu = {0};
  lv_choice_t entries[] = {{70, 7, 0, 10}, {5, 11, 0, 20}, {90, 9, 0, 30}, {1, 4, 0, 40}, {5, 10, 0, 50}};
  menu.b = entries; menu.e = entries + 5;
  g_intorder[0] = 1; g_intorder[1] = 5; g_intorder[2] = 8; g_nintorder = 3;
  uint32_t domestic[] = {2, 2, 1};
  fl26_swiss_ciorder(domestic, 3);
  assert(lv_ready(&menu) == 91 && ready_calls == 1);
  assert(entries[0].cid == 1 && entries[1].extra == 20 && entries[2].extra == 50);
  assert(entries[3].cid == 70 && entries[4].cid == 90 && menu.e == entries + 5);
  assert(region == 1);  /* A popup return can reconstruct the same category. */

  region = 2;
  entries[0].cid = 101; entries[1].cid = 102;
  co_sort(&menu, "test");
  assert(entries[0].cid == 101);  /* Ready alone leaves domestic lists alone. */
  lv_orig_active = inactive;
  co_sort(&menu, "test");
  assert(entries[0].cid == 102 && entries[1].cid == 101);
  domestic[1] = 1; domestic[2] = 2;
  fl26_swiss_ciorder(domestic, 3);
  co_sort(&menu, "test");
  assert(entries[0].cid == 101 && entries[1].cid == 102 && g_intorder[0] == 1 && g_nintorder == 3);
  assert(region == 2);
  region = 0;
  assert(!lv_international(&menu) && !region && !owned_key && assigned == consumed && assigned == 11);
  puts("international selector: Ready-only, stable entries, separate domestic reconfiguration OK");
  return 0;
}
