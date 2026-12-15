#define I1_ZS_RVA     0x073fe0
#define I1_ZS_ROWS    3
#define I1_ZS_GS      0x07b010
#define I1_ZS_NGS     0x07b030
static const uint8_t I1_ZS_TABLE[I1_ZS_ROWS * 8] = {
  0,0,0,0,0,0,0,0, 0,0,0,0,0,0,0,0, 0,0,0,0,0,0,0,0 };
typedef struct { uint32_t rva; uint8_t n; uint8_t b[80]; } i1_zs_sig_t;
static const i1_zs_sig_t I1_ZS_SIG[] = {
  {0x057d41,79,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},

  {0x00d893,25,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                0,0,0,0,0}},
  {0x00d8dc,6,{0,0,0,0,0,0}},
};

static int i1_zs_install(unsigned char* s)
{
  unsigned ok = 0, n = sizeof I1_ZS_SIG / sizeof *I1_ZS_SIG;
  if (s) {
    const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
    if (nt->OptionalHeader.SizeOfImage > I1_ZS_NGS + 4 && !memcmp(s + I1_ZS_RVA, I1_ZS_TABLE, sizeof I1_ZS_TABLE))
      while (ok < n && !memcmp(s + I1_ZS_SIG[ok].rva, I1_ZS_SIG[ok].b, I1_ZS_SIG[ok].n)) ok++;
  }
  if (ok != n) {
    logf("fl26brasil: zone strip splits -- swiss build not recognised (%u of %u site(s)); ZSPLITS NOT checked against "
         "the world (HI-REGNUM-FL26)", ok, n);
    return 0;
  }
  int ng = *(const int*)(s + I1_ZS_NGS);
  const uint16_t* gs = (const uint16_t*)(s + I1_ZS_GS);
  if (ng <= 0 || ng > 4) {
    logf("fl26brasil: zone strip splits -- no gsplit line read by the swiss (%d); ZSPLITS left as built (HI-REGNUM-FL26)", ng);
    return 0;
  }
  uint8_t tab[sizeof I1_ZS_TABLE];
  memcpy(tab, I1_ZS_TABLE, sizeof tab);
  int cleared = 0;
  for (int k = 0; k < I1_ZS_ROWS; k++) {
    uint16_t* row = (uint16_t*)(tab + 8 * k);
    int world = 0;
    for (int g = 0; g < ng; g++)
      world |= gs[4 * g + 1] == row[0] && gs[4 * g + 2] == row[1] && gs[4 * g + 3] == row[2];
    if (world) continue;
    logf("fl26brasil: zone strip splits -- ZSPLITS {%u,%u,%u} is no gsplit of this world; cleared (HI-REGNUM-FL26)",
         (unsigned)row[0], (unsigned)row[1], (unsigned)row[2]);
    row[0] = row[1] = row[2] = 0xffff;
    cleared++;
  }
  if (!cleared) return 0;
  DWORD old, ignored;
  if (!VirtualProtect(s + I1_ZS_RVA, sizeof tab, PAGE_READWRITE, &old)) {
    logf("fl26brasil: zone strip splits -- VirtualProtect refused; nothing written (HI-REGNUM-FL26)");
    return 0;
  }
  memcpy(s + I1_ZS_RVA, tab, sizeof tab);
  VirtualProtect(s + I1_ZS_RVA, sizeof tab, old, &ignored);
  logf("fl26brasil: zone strip splits -- swiss 0.4.1b: %d of %d ZSPLITS row(s) cleared, %d kept as gsplit lines "
       "(HI-REGNUM-FL26)", cleared, I1_ZS_ROWS, I1_ZS_ROWS - cleared);
  return cleared;
}
