#define I1_ACC_RVA      0x06d380
#define I1_ACC_BEL      14
#define I1_ACC_JPL      115
#define I1_ACC_TIERCALL 0x0487e9
#define I1_ACC_TIER     0x0488b0
#define I1_ACC_REGION   0x053dd0
#define I1_ACC_STUB     0x065f00
static const uint8_t I1_ACC_TABLE[128] = {
  0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0,
  0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0,
  0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0,
  0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0 };
static const i1_cw_sig_t I1_ACC_SIG[] = {
  {0x0487d0,34,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {I1_ACC_TIER,16,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {I1_ACC_REGION,42,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                     0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                     0,0,0,0}},
};

#define I1_ACC_STUB_N 31
static int i1_acesso_stub(uint8_t* o)
{
  static const uint8_t k[I1_ACC_STUB_N] = { 0, 0,0,0,0, 0,0,0, 0,0,0,0,0, 0,0, 0,0,
                                            0,0,0, 0,0,0,0,0, 0,0,0,0, 0, 0 };
  memcpy(o, k, sizeof k);
  int32_t t = I1_ACC_TIER - (I1_ACC_STUB + 13), r = I1_ACC_REGION - (I1_ACC_STUB + 25);
  memcpy(o + 9, &t, 4);
  memcpy(o + 21, &r, 4);
  return I1_ACC_STUB_N;
}
static int i1_acesso_write(unsigned char* p, const void* b, size_t n, DWORD prot)
{
  DWORD old, ignored;
  if (!VirtualProtect(p, n, prot, &old)) return 0;
  memcpy(p, b, n);
  VirtualProtect(p, n, old, &ignored);
  FlushInstructionCache(GetCurrentProcess(), p, n);
  return 1;
}

static int i1_acesso_install(unsigned char* s)
{
  unsigned ok = 0, n = sizeof I1_ACC_SIG / sizeof *I1_ACC_SIG;
  int cave = 0;
  if (s) {
    const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
    if (nt->OptionalHeader.SizeOfImage > I1_ACC_RVA + sizeof I1_ACC_TABLE && !memcmp(s + I1_ACC_RVA, I1_ACC_TABLE, sizeof I1_ACC_TABLE)) {
      while (ok < n && !memcmp(s + I1_ACC_SIG[ok].rva, I1_ACC_SIG[ok].b, I1_ACC_SIG[ok].n)) ok++;
      cave = 1;
      for (unsigned i = 0; i < 32; i++) cave &= s[I1_ACC_STUB + i] == 0;
    }
  }
  if (ok != n || !cave) {
    logf("fl26brasil: Club World Cup access -- swiss build not recognised (%u of %u site(s), slack %s); the Belgian "
         "place and pot 4's champions NOT corrected (HOM-R2d-03)", ok, n, cave ? "free" : "not free");
    return 0;
  }
  uint8_t stub[I1_ACC_STUB_N];
  i1_acesso_stub(stub);
  int32_t to = I1_ACC_STUB - (I1_ACC_TIERCALL + 5);
  uint16_t jpl = I1_ACC_JPL;
  if (!i1_acesso_write(s + I1_ACC_STUB, stub, sizeof stub, PAGE_EXECUTE_READWRITE)
      || !i1_acesso_write(s + I1_ACC_TIERCALL + 1, &to, 4, PAGE_EXECUTE_READWRITE)
      || !i1_acesso_write(s + I1_ACC_RVA + 4 * I1_ACC_BEL, &jpl, 2, PAGE_READWRITE)) {
    logf("fl26brasil: Club World Cup access -- VirtualProtect refused; changes may be partial (HOM-R2d-03)");
    return 0;
  }
  logf("fl26brasil: Club World Cup access -- swiss 0.4.1b: pot 2's Belgian place reg 155 -> %u; pot 4 takes the "
       "champion of a cup of ours only when its leagues reach no competition of the game (HOM-R2d-03)", (unsigned)jpl);
  return 1;
}
