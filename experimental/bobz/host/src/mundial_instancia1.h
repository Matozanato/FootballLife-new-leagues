typedef struct { uint32_t rva; uint8_t imm, len, n; uint8_t b[9]; } i1_site_t;
static const i1_site_t I1_CWC_KO_SITES[] = {
  {0x00a7ed,1,4,5,{0,0,0,0,0}},
  {0x00a7fd,3,2,5,{0,0,0,0,0}},
  {0x00e4ec,1,4,5,{0,0,0,0,0}},
  {0x00e4fc,3,2,5,{0,0,0,0,0}},
  {0x00e5b1,1,4,5,{0,0,0,0,0}},
  {0x00e63e,1,4,5,{0,0,0,0,0}},
  {0x00e66f,7,2,9,{0,0,0,0,0,0,0,0,0}},
  {0x00f1ac,1,4,5,{0,0,0,0,0}},
  {0x020a92,3,4,7,{0,0,0,0,0,0,0}},
  {0x020ad9,3,4,7,{0,0,0,0,0,0,0}},
  {0x020bfb,2,4,6,{0,0,0,0,0,0}},
  {0x021315,3,4,7,{0,0,0,0,0,0,0}},
  {0x0221b7,3,4,7,{0,0,0,0,0,0,0}},
  {0x0221fd,3,4,7,{0,0,0,0,0,0,0}},
  {0x022d18,3,4,7,{0,0,0,0,0,0,0}},
  {0x022d55,3,4,7,{0,0,0,0,0,0,0}},
  {0x033644,2,2,4,{0,0,0,0}},
};
#define I1_CWC_KO_N (sizeof I1_CWC_KO_SITES / sizeof *I1_CWC_KO_SITES)
static int g_i1_cwc;

static int i1_cwc_retarget(unsigned char* s, uint16_t ko)
{
  if (!s || ko == 200) return 0;
  const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
  if (nt->OptionalHeader.SizeOfImage < 0x34000) return 0;
  for (unsigned i = 0; i < I1_CWC_KO_N; i++)
    if (memcmp(s + I1_CWC_KO_SITES[i].rva, I1_CWC_KO_SITES[i].b, I1_CWC_KO_SITES[i].n)) return 0;
  for (unsigned i = 0; i < I1_CWC_KO_N; i++) {
    const i1_site_t* t = &I1_CWC_KO_SITES[i];
    unsigned char* p = s + t->rva + t->imm;
    DWORD old, ignored;
    if (!VirtualProtect(p, t->len, PAGE_EXECUTE_READWRITE, &old)) return (int)i;
    uint32_t v = ko;
    memcpy(p, &v, t->len);
    VirtualProtect(p, t->len, old, &ignored);
    FlushInstructionCache(GetCurrentProcess(), p, t->len);
  }
  return (int)I1_CWC_KO_N;
}
static void i1_cwc_install(unsigned char* s)
{
  if (!g_cwc_every) return;
  int n = i1_cwc_retarget(s, g_cwc_ko);
  g_i1_cwc = n == (int)I1_CWC_KO_N;
  if (g_i1_cwc)
    logf("fl26brasil: Club World Cup -- swiss 0.4.1b knockout reg 200 -> %u at %d site(s); cycle every %u from %u kept "
         "at set_clubs reg 1 (A-01)", (unsigned)g_cwc_ko, n, (unsigned)g_cwc_every, (unsigned)g_cwc_first);
  else
    logf("fl26brasil: Club World Cup -- swiss build not recognised (%d of %u site(s)); cwc32 NOT applied to the "
         "instance that runs it", n, (unsigned)I1_CWC_KO_N);
}

static int i1_cwc_fora_do_ciclo(uint16_t rid)
{
  if (rid != CWC_REG || !g_i1_cwc || cwc_cycle_year()) return 0;
  static int dito = -1;
  int gd = game_date(), ano = gd < 0 ? -1 : gd / 365 + (gd % 365 >= 182);
  if (dito != ano) {
    dito = ano;
    logf("fl26brasil: Club World Cup -- %d is not a cycle year (every %u from %u): set_clubs reg 1 left empty (A-01)",
         ano, (unsigned)g_cwc_every, (unsigned)g_cwc_first);
  }
  return 1;
}
