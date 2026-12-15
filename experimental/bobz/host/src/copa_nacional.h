#define DCUP_RVA 0x1542d30
static const unsigned char SIG_DCUP[19] = {
  0,0, 0,0, 0,0, 0,0,0,0, 0,0,0,0,0,0,0,0,0 };

static const struct { uint16_t rid; uint8_t formato; } DCUP_NATIONAL[] = { { 31, 2 },
                                                                         { 20480, 30 } };
typedef uint16_t (*dcup_fn)(uint16_t league);
unsigned char* g_tramp_dcup = 0;
static int hook(unsigned char* target, const unsigned char* sig, int n, void* handler, unsigned char** tramp_out);

static uint16_t dcup_pick(uint16_t r, uint16_t nacional, unsigned liga_reg, int copa_ok, unsigned copa_reg)
{
  if (r == 0xffff || r == nacional || !copa_ok || liga_reg != copa_reg) return r;
  return nacional;
}

uint16_t dcup_handler(uint16_t league)
{
  uint16_t r = ((dcup_fn)(uintptr_t)g_tramp_dcup)(league);
  if (r == 0xffff || league == 0xffff) return r;
  unsigned char* L = get_rec(league);
  if (!L) return r;
  for (size_t i = 0; i < sizeof DCUP_NATIONAL / sizeof DCUP_NATIONAL[0]; i++) {
    unsigned char* C = get_rec(DCUP_NATIONAL[i].rid);
    int ok = C && ((*(uint32_t*)(C + 0x308) >> 23) & 0x3f) == DCUP_NATIONAL[i].formato;
    uint16_t n = dcup_pick(r, DCUP_NATIONAL[i].rid, rec_region(L), ok, ok ? rec_region(C) : 0xffffu);
    if (n != r) {
      static int said = 0;
      if (said < 20) {
        said++;
        logf("fl26brasil: copa nacional -- liga %u (região %u): %u -> %u (chamador %p)", (unsigned)league,
             rec_region(L), (unsigned)r, (unsigned)n, __builtin_return_address(0));
      }
      return n;
    }
  }
  return r;
}

static int dcup_install(uint64_t exe_base)
{
  return hook((unsigned char*)(uintptr_t)(exe_base + DCUP_RVA), SIG_DCUP, 19, (void*)dcup_handler, &g_tramp_dcup);
}
