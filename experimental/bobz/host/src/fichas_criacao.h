#define FC_CALL_RVA 0x1266d76
#define FC_ADD_RVA  0x1266490
#define FC_CLUBS    0x40000
typedef uint32_t* (*fc_add_fn)(unsigned char* ctx, uint32_t* out, uint32_t* src, uint8_t* blank, uint32_t* own);
#ifdef FC_TEST
static uint32_t* fc_test_add(unsigned char* ctx, uint32_t* out, uint32_t* src, uint8_t* blank, uint32_t* own);
#define FC_ADD() fc_test_add
#else
static unsigned char* near_alloc(uint64_t exe_base);
#define FC_ADD() ((fc_add_fn)(uintptr_t)(g_base + FC_ADD_RVA))
#endif
static uint32_t g_fc_value[FC_CLUBS];
static uint32_t g_fc_row[FC_CLUBS];
static unsigned g_fc_made, g_fc_shared;

uint32_t* fc_add(unsigned char* ctx, uint32_t* out, uint32_t* src, uint8_t* blank, uint32_t* own)
{
  fc_add_fn add = FC_ADD();
  if (*(int32_t*)(ctx + 0x78) != 9) return add(ctx, out, src, blank, own);

  uint32_t club = (*own != 0xffffffffu ? *own : *src) >> 14;
  if (club >= FC_CLUBS - 1) return add(ctx, out, src, blank, own);
  unsigned char* first = *(unsigned char**)ctx;
  size_t rows = (size_t)(*(unsigned char**)(ctx + 8) - first) / TEAM_STRIDE;
  if (!rows) {
    memset(g_fc_value, 0, sizeof g_fc_value); memset(g_fc_row, 0, sizeof g_fc_row);
    g_fc_made = g_fc_shared = 0;
  }
  uint32_t value = g_fc_value[club], row = g_fc_row[club];
  if (value && row < rows && *(uint32_t*)(first + (size_t)row * TEAM_STRIDE) == value) {
    *out = value;
    if (!(g_fc_shared++ & 0x3ff))
      logf("fl26brasil: fichas -- club %u listed again, record %08x kept (%u made, %u shared so far)",
           (unsigned)club, value, g_fc_made, g_fc_shared);
    return out;
  }
  uint32_t* r = add(ctx, out, src, blank, own);
  g_fc_value[club] = *out; g_fc_row[club] = (uint32_t)rows; g_fc_made++;
  return r;
}
#ifndef FC_TEST

static int fc_install(uint64_t exe_base)
{
  static const unsigned char before[8] = { 0, 0, 0, 0, 0, 0, 0, 0 };
  unsigned char* s = (unsigned char*)(uintptr_t)(exe_base + FC_CALL_RVA);
  int rc = 0;
  DWORD old;
  unsigned char* t = 0;
  if (memcmp(s - 8, before, 8) || s[0] != 0xe8 ||
      (uint64_t)(uintptr_t)(s + 5) + *(int32_t*)(s + 1) != exe_base + FC_ADD_RVA) rc = 2;
  else if (!(t = near_alloc(exe_base))) rc = 3;
  else {
    int64_t rel = (int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(s + 5);

    t[0] = 0x48; t[1] = 0xb8; *(uint64_t*)(t + 2) = (uint64_t)(uintptr_t)fc_add; t[10] = 0xff; t[11] = 0xe0;
    if (rel > 0x7fffffffll || rel < -0x80000000ll) rc = 4;
    else if (!VirtualProtect(s, 5, PAGE_EXECUTE_READWRITE, &old)) rc = 5;
    else {
      *(int32_t*)(s + 1) = (int32_t)rel;
      VirtualProtect(s, 5, old, &old);
      FlushInstructionCache(GetCurrentProcess(), s, 5);
    }
  }
  logf("fl26brasil: fichas -- one record per club at Master League creation %s (%d)",
       rc ? "NOT installed" : "installed at 0x141266d76", rc);
  return rc;
}
#endif
