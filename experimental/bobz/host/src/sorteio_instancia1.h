typedef struct { uint16_t reg, mode, ntier, tier[6]; uint32_t kmask, done_key; } i1_cupdraw_t;
typedef struct { uint32_t rva; uint8_t n; uint8_t b[24]; } i1_cd_sig_t;
static const i1_cd_sig_t I1_CD_SIG[] = {
  {0x013293,10,{0,0,0,0,0,0,0,0,0,0}},
  {0x0132af, 7,{0,0,0,0,0,0,0}},
  {0x0132c3,11,{0,0,0,0,0,0,0,0,0,0,0}},
  {0x013350, 8,{0,0,0,0,0,0,0,0}},
  {0x013380, 5,{0,0,0,0,0}},
  {0x01354b, 7,{0,0,0,0,0,0,0}},
  {0x013589, 7,{0,0,0,0,0,0,0}},
  {0x013618, 5,{0,0,0,0,0}},
  {0x0136a3, 5,{0,0,0,0,0}},
  {0x0136d1,16,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x013800, 4,{0,0,0,0}},
  {0x013823,20,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x013837, 2,{0,0}},
};
#define I1_CD_NSIG (sizeof I1_CD_SIG / sizeof *I1_CD_SIG)
#define I1_NCD     0x0a6f10
#define I1_CD      0x0a6f20
#define I1_CD_MAX  512

#ifdef FL26_I1CD_TEST
unsigned char* i1cd_t_round(uint16_t reg, uint32_t kind);
int i1cd_t_rec(uint16_t reg);
int i1cd_t_date(void);
int i1cd_t_timeline(void);
uint32_t i1cd_t_user(void);
int i1cd_t_jogada(void);
unsigned char* i1cd_t_match(unsigned char* rnd, int s, int leg);
#define I1CD_ROUND(r, k)     i1cd_t_round(r, k)
#define I1CD_REC(r)          i1cd_t_rec(r)
#define I1CD_DATE()          i1cd_t_date()
#define I1CD_TIMELINE()      i1cd_t_timeline()
#define I1CD_USER()          i1cd_t_user()
#define I1CD_JOGADA()        i1cd_t_jogada()
#define I1CD_MATCH(r, s, l)  i1cd_t_match(r, s, l)
#else

static int i1cd_jogada(void)
{
  uint32_t cap; const unsigned char* t = car_tabela(&cap);
  if (!t) return -1;
  for (uint32_t i = 0; i < cap; i++) if (car_jogada(t + (size_t)i * MATCH_STRIDE)) return 1;
  return 0;
}
#define I1CD_ROUND(r, k)     ko_round(r, k)
#define I1CD_REC(r)          (get_rec(r) != 0)
#define I1CD_DATE()          game_date()
#define I1CD_TIMELINE()      (abs_day(), g_timeline)
#define I1CD_USER()          state_user()
#define I1CD_JOGADA()        i1cd_jogada()
#define I1CD_MATCH(r, s, l)  ko_slot_match(r, s, l)

#define I1CD_NOSSA(r)        (orc_owned(r) || ((r) == CHSC && chsc_ativa()))
#endif
#ifndef I1CD_NOSSA
#define I1CD_NOSSA(r)        0
#endif

typedef struct { uint32_t rva; uint8_t n; uint8_t b[44]; } i1_cf_sig_t;
static const i1_cf_sig_t I1_CF_SIG[] = {
  {0x0189fd,42,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x018a45, 7,{0,0,0,0,0,0,0}},
  {0x018aa4, 7,{0,0,0,0,0,0,0}},
  {0x018aaf, 7,{0,0,0,0,0,0,0}},
  {0x018abf, 8,{0,0,0,0,0,0,0,0}},
  {0x018ae0, 8,{0,0,0,0,0,0,0,0}},
  {0x018aea, 6,{0,0,0,0,0,0}},
  {0x018af5, 8,{0,0,0,0,0,0,0,0}},
  {0x018b00,14,{0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x018b40, 3,{0,0,0}},
  {0x018b53, 7,{0,0,0,0,0,0,0}},
  {0x018b68, 7,{0,0,0,0,0,0,0}},
  {0x011c00, 8,{0,0,0,0,0,0,0,0}},
  {0x011c25, 8,{0,0,0,0,0,0,0,0}},
  {0x013541,10,{0,0,0,0,0,0,0,0,0,0}},
  {0x00d9e0,24,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
};
#define I1_CF_NSIG  (sizeof I1_CF_SIG / sizeof *I1_CF_SIG)
#define I1_CF_NCCUP 0x07d4c4
#define I1_CF_CCUP  0x07d4d0
#define I1_CF_SIZE  0x274
#define I1_CF_MAX   512
#define I1_CF_ABS   0x00d9e0
#ifndef FL26_I1CD_TEST
static int i1cf_nossa(uint16_t ko, int ano)
{
  for (int i = 0; i < brreg_count; i++) if (brreg[i].cup == ko && brreg_in_year(&brreg[i], ano)) return 1;
  return 0;
}
#define I1CF_HOJE()           today()
#define I1CF_ANO()            orc_cal_year()
#define I1CF_NOSSA(ko, a)     i1cf_nossa(ko, a)
#define I1CF_PARTIDAS(ko, a)  br_reg_matches(ko, a, 0)
#define I1CF_PRONTO()         (orc_blk() != 0)
#elif !defined(I1CF_NOSSA)
#define I1CF_HOJE()           (-1)
#define I1CF_ANO()            (-1)
#define I1CF_NOSSA(ko, a)     0
#define I1CF_PARTIDAS(ko, a)  0
#endif
#ifndef I1CF_PRONTO
#define I1CF_PRONTO()         1
#endif
static unsigned char* g_i1_cf_s;
static void i1_cf_install(unsigned char* s)
{
  g_i1_cf_s = 0;
  if (!s) return;
  const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
  unsigned ok = nt->OptionalHeader.SizeOfImage >= I1_CF_CCUP + I1_CF_MAX * I1_CF_SIZE ? 0 : I1_CF_NSIG + 1;
  while (ok < I1_CF_NSIG && !memcmp(s + I1_CF_SIG[ok].rva, I1_CF_SIG[ok].b, I1_CF_SIG[ok].n)) ok++;
  if (ok != I1_CF_NSIG) {
    logf("fl26brasil: cup fill days -- swiss build not recognised (%u of %u site(s)); a cup of ours may be filled again "
         "after a load", ok > I1_CF_NSIG ? 0 : ok, (unsigned)I1_CF_NSIG);
    return;
  }
  g_i1_cf_s = s;
  logf("fl26brasil: cup fill days -- swiss 0.4.1b g_ccup at +%#x: a loaded save keeps its cups of this layer as filled "
       "(CHI-LIGUILLA-1112, %u sites)", I1_CF_CCUP, (unsigned)I1_CF_NSIG);
}
static int i1cf_ord(int d) { return d >= 182 ? d - 182 : d + 183; }

static int i1_cf_sincroniza(void)
{
  unsigned char* s = g_i1_cf_s;
  int d = s ? I1CF_HOJE() : -1, ano = I1CF_ANO(), marcadas = 0;
  if (d < 1 || d > 365 || ano < 2026) return 0;
  int ad = ((int (*)(void))(uintptr_t)(s + I1_CF_ABS))(), n = *(const int*)(s + I1_CF_NCCUP);
  static int visto = -1;
  if (ad < 0 || ad == visto || n < 0 || n > I1_CF_MAX) return 0;
  int temporada = (ad + 183) / 365, hoje = i1cf_ord(d);
  for (int k = 0; k < n; k++) {
    unsigned char* c = s + I1_CF_CCUP + (size_t)k * I1_CF_SIZE;
    uint16_t ko = *(const uint16_t*)(c + 2), fill = *(const uint16_t*)(c + 0x128), nd = *(const uint16_t*)(c + 0x12c);
    const uint16_t* dias = (const uint16_t*)(c + 0x130);
    int* feito = (int*)(c + 0x200);
    if (!fill || fill > 365 || nd > 8 || *feito == temporada || (c[0x210] && *(const uint16_t*)(c + 4))) continue;
    int f = i1cf_ord(fill), ultimo = nd && dias[0] && i1cf_ord(dias[0]) > f ? i1cf_ord(dias[0]) - 1 : f + 7;
    if ((hoje < 183) != (f < 183) || hoje > ultimo || (f < 183) != (ultimo < 183)) continue;
    int um_ano = 1;
    for (unsigned j = 0; j < nd; j++) um_ano &= dias[j] < 365 && (i1cf_ord(dias[j]) < 183) == (f < 183);
    if (!um_ano || !I1CF_NOSSA(ko, ano) || I1CF_PARTIDAS(ko, ano) <= 0) continue;
    *feito = temporada; marcadas++;
    logf("fl26brasil: cup %u -- edition %d already ours (registered, its matches made): kept as filled for season %d, "
         "instance 1 does not fill it again on day %d (CHI-LIGUILLA-1112)", (unsigned)ko, ano, temporada, d);
  }
  if (I1CF_PRONTO()) visto = ad;
  return marcadas;
}

static unsigned char* g_i1_cd_s;
static int g_i1_cd_tl = -1, g_i1_cd_dia = -1, g_i1_cd_carga = -1;
static uint32_t g_i1_cd_user;
static unsigned char g_i1_cd_feito[I1_CD_MAX];
static unsigned g_i1_cd_mantidas;

static int i1cd_rodadas(const i1_cupdraw_t* c, unsigned char** rounds, uint32_t* found, uint32_t* ckey)
{
  int nr = 0; uint32_t f = 0;
  for (int pass = c->kmask ? 0 : 1; pass < 2 && !nr; pass++) {
    uint32_t mask = pass ? 0xffffffffu : c->kmask;
    f = 0;
    for (uint32_t kind = 0x20; kind < 0x40 && nr < 16; kind++) {
      if (!(mask >> (kind - 0x20) & 1)) continue;
      unsigned char* r = I1CD_ROUND(c->reg, kind);
      if (!r || *(uint16_t*)r != c->reg || ko_slots(r) < 1 || ko_slots(r) > 16) continue;
      int dup = 0;
      for (int i = 0; i < nr; i++) dup |= rounds[i] == r;
      if (!dup) { rounds[nr++] = r; f |= 1u << (kind - 0x20); }
    }
    if (pass == 0 && f != c->kmask) nr = 0;
  }
  if (!nr) return 0;
  *found = f;
  *ckey = ((uint32_t)*(uint16_t*)(ko_slot(rounds[0], 0) + 2) << 16) ^ (uint32_t)(uintptr_t)rounds[0];
  return nr;
}

static int i1cd_colocados(unsigned char** rounds, int nr, int gd)
{
  int nc = 0;
  for (int i = 0; i < nr; i++)
    for (int s = 0; s < ko_slots(rounds[i]); s++) {
      uint32_t* sl = ko_slot(rounds[i], s);
      int k0 = (sl[0] & KO_TBD) != KO_TBD, k1 = (sl[1] & KO_TBD) != KO_TBD;
      if (!k0 && !k1) continue;
      const uint16_t* ids = (const uint16_t*)(sl + 2);
      for (int l = 0; l < 2; l++) {
        if (ids[l] == 0xffff) continue;
        unsigned char* m = I1CD_MATCH(rounds[i], s, l);
        if (m && (m[7] & 0x40)) return -1;
        int md = m ? ko_mdate(m) : -1;
        if (md >= 0 && md < gd) return -1;
      }
      nc += k0 + k1;
    }
  return nc;
}

static void i1cd_nossas(unsigned char* s, int gd)
{
  static int dia = -1, nvisto = -1; static unsigned nn; static uint16_t idx[64]; static uint32_t dito[64];
  int n = *(int*)(s + I1_NCD);
  if (n < 0 || n > I1_CD_MAX) return;
  if (gd != dia || n != nvisto) {
    unsigned m = 0;
    for (int i = 0; i < n && m < 64; i++) {
      const i1_cupdraw_t* c = (const i1_cupdraw_t*)(s + I1_CD) + i;
      if (!c->reg || !I1CD_REC(c->reg) || !I1CD_NOSSA(c->reg)) continue;
      if (m >= nn || idx[m] != i) dito[m] = 0;
      idx[m++] = (uint16_t)i;
    }
    dia = gd; nvisto = n; nn = m;
  }
  for (unsigned j = 0; j < nn; j++) {
    i1_cupdraw_t* c = (i1_cupdraw_t*)(s + I1_CD) + idx[j];
    unsigned char* rounds[16]; uint32_t found, ckey;
    if (!i1cd_rodadas(c, rounds, &found, &ckey) || (ckey == c->done_key && found == c->kmask)) continue;
    c->kmask = found; c->done_key = ckey;
    if (dito[j] != ckey) {
      dito[j] = ckey;
      logf("fl26brasil: cup %u is drawn by this layer: instance 1 does not draw it (SORTEIO-NOSSAS-1112), day %d",
           (unsigned)c->reg, gd % 365);
    }
  }
}

__declspec(dllexport) int fl26_brasil_i1_sorteio_portao(void)
{
  i1_cf_sincroniza();
  unsigned char* s = g_i1_cd_s;
  if (!s) return 0;
  int gd = I1CD_DATE();
  uint32_t u = gd < 0 ? 0 : I1CD_USER();
  if (!u) return 0;
  int tl = I1CD_TIMELINE();

  if (g_i1_cd_dia < 0 || tl != g_i1_cd_tl || u != g_i1_cd_user) {
    g_i1_cd_tl = tl; g_i1_cd_user = u; g_i1_cd_dia = gd; g_i1_cd_carga = -1;
    memset(g_i1_cd_feito, 0, sizeof g_i1_cd_feito);
  }
  i1cd_nossas(s, gd);
  if (gd != g_i1_cd_dia || g_i1_cd_carga == 0) return 0;
  int n = *(int*)(s + I1_NCD), kept = 0;
  if (n > I1_CD_MAX) n = I1_CD_MAX;
  for (int i = 0; i < n; i++) {
    i1_cupdraw_t* c = (i1_cupdraw_t*)(s + I1_CD) + i;
    if (g_i1_cd_feito[i] || !c->reg || !I1CD_REC(c->reg)) continue;
    unsigned char* rounds[16]; uint32_t found, ckey;
    int nr = i1cd_rodadas(c, rounds, &found, &ckey);
    if (!nr) continue;
    if (ckey == c->done_key) { g_i1_cd_feito[i] = 1; continue; }
    int nc = i1cd_colocados(rounds, nr, gd);
    if (nc < 0) { g_i1_cd_feito[i] = 1; continue; }
    if (nc < 4) continue;
    if (g_i1_cd_carga < 0) g_i1_cd_carga = I1CD_JOGADA();
    if (g_i1_cd_carga != 1) { g_i1_cd_carga = 0; return kept; }
    c->kmask = found; c->done_key = ckey; g_i1_cd_feito[i] = 1;
    kept++; g_i1_cd_mantidas++;
    logf("fl26brasil: cup %u kept as the save holds it: instance 1 does not draw it again (%u round(s); HI-RELOAD-DIVERGE)",
         (unsigned)c->reg, (unsigned)nr);
  }
  if (kept) logf("fl26brasil: %d cup(s) of the loaded save kept, %u so far (HI-RELOAD-DIVERGE), day %d", kept,
                 g_i1_cd_mantidas, gd % 365);
  return kept;
}

#ifndef FL26_I1CD_TEST
static void i1_cd_install(unsigned char* s)
{
  g_i1_cd_s = 0;
  i1_cf_install(s);
  if (!s) return;
  const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
  if (nt->OptionalHeader.SizeOfImage < I1_CD + I1_CD_MAX * sizeof(i1_cupdraw_t)) {
    logf("fl26brasil: cup draws -- swiss build not recognised (image too small); a loaded save's cups may be drawn again");
    return;
  }
  for (unsigned i = 0; i < I1_CD_NSIG; i++)
    if (memcmp(s + I1_CD_SIG[i].rva, I1_CD_SIG[i].b, I1_CD_SIG[i].n)) {
      logf("fl26brasil: cup draws -- swiss build not recognised (site %#x); a loaded save's cups may be drawn again",
           I1_CD_SIG[i].rva);
      return;
    }
  g_i1_cd_s = s;
  logf("fl26brasil: cup draws -- swiss 0.4.1b g_cd at +%#x: a loaded save keeps its cups' draws (HI-RELOAD-DIVERGE, %u sites)",
       I1_CD, (unsigned)I1_CD_NSIG);
}
#endif
