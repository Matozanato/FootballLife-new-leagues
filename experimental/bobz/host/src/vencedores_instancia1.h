typedef struct { uint16_t reg; int day; uint32_t club; } i1_cupwin_t;
typedef struct { uint32_t rva; uint8_t n; uint8_t b[72]; } i1_cw_sig_t;
static const i1_cw_sig_t I1_CW_SIG[] = {
  {0x00d990,72,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x00d9e0,24,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x01301a,54,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x00c49c, 4,{0,0,0,0}},
  {0x00d0d3, 7,{0,0,0,0,0,0,0}},
  {0x00d12d, 7,{0,0,0,0,0,0,0}},
  {0x00d150, 7,{0,0,0,0,0,0,0}},
  {0x00d15c,13,{0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x017119, 6,{0,0,0,0,0,0}},
  {0x01714b, 6,{0,0,0,0,0,0}},

  {0x017b75, 7,{0,0,0,0,0,0,0}},
  {0x04154d,28,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x046ed2,28,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x012b64,43,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},

  {0x01a9cb,17,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x045c47,25,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
};
#define I1_CW_NSIG    (sizeof I1_CW_SIG / sizeof *I1_CW_SIG)
#define I1_CUPWIN_OF  0x00d990
#define I1_ABS_DAY    0x00d9e0
#define I1_NCUPWIN    0x1ff900
#define I1_CUPWIN     0x1ff910
#define I1_CUPWIN_N   512
#define I1_NLPRE      0x0a4ee0
#define I1_LPRE       0x0a4ef0
#define I1_LPRE_SIZE  0x180
#define I1_LPRE_MAX   16
#define I1_CW_KEEP    60
#define I1_CW_AGE     330
#define I1_STATE_SYNC 0x03b3a0
#define I1_NFINAL     0x1d58f4
#define I1_FINAL      0x1d5900
#define I1_FINAL_N    1024
#define I1_FT_AGE     120
#define I1_FT_NY      330
#define I1_ACCESS     0x07b038
#define I1_NACCESS    0x07b040
#define I1_ACCESS_MAX 0x400
typedef struct { uint16_t reg; uint16_t n; int day; uint32_t club[40]; } i1_final_t;
static unsigned char* g_i1_cw;

static int i1_cw_install(unsigned char* s)
{
  unsigned ok = 0;
  if (s) {
    const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
    if (nt->OptionalHeader.SizeOfImage >= I1_CUPWIN + I1_CUPWIN_N * sizeof(i1_cupwin_t))
      while (ok < I1_CW_NSIG && !memcmp(s + I1_CW_SIG[ok].rva, I1_CW_SIG[ok].b, I1_CW_SIG[ok].n)) ok++;
  }
  g_i1_cw = ok == I1_CW_NSIG ? s : 0;
  if (g_i1_cw)
    logf("fl26brasil: pre-round cup winners -- swiss 0.4.1b keeps recognised (%u site(s)); the winners its "
         "pre-rounds ask for are kept here and given to it (B-05)", ok);
  else
    logf("fl26brasil: pre-round cup winners -- swiss build not recognised (%u of %u site(s)); winners NOT "
         "given to the instance that fills the pre-rounds", ok, (unsigned)I1_CW_NSIG);
  return g_i1_cw != 0;
}

static unsigned i1_cw_fontes(uint16_t* out, unsigned cap)
{
  int nl = g_i1_cw ? *(const int*)(g_i1_cw + I1_NLPRE) : 0;
  const unsigned char* l = g_i1_cw + I1_LPRE;
  unsigned n = 0;
  if (nl > I1_LPRE_MAX) nl = 0;
  for (int i = 0; i < nl; i++) {
    const unsigned char* p = l + (size_t)i * I1_LPRE_SIZE;
    unsigned ties = *(const uint16_t*)(p + 6);
    for (unsigned j = 0; ties <= I1_LPRE_MAX && j < 2 * ties; j++) {
      uint16_t r = ((const uint16_t*)(p + 0xc))[j];
      int skip = p[0x4c + j] != 0 || !r;
      for (int k = 0; k < nl && !skip; k++) {
        const uint16_t* m = (const uint16_t*)(l + (size_t)k * I1_LPRE_SIZE);
        skip = r == m[0] || (r > 1024 && (r & 0x3ff) == m[0] && (r >> 10) <= (m[3] > 8 ? m[3] : 8));
      }
      for (unsigned k = 0; k < n && !skip; k++) skip = out[k] == r;
      if (!skip && n < cap) out[n++] = r;
    }
  }
  return n;
}

static int i1_cw_publicar(uint16_t reg, uint32_t club, int idade)
{
  int ad = ((int (*)(void))(uintptr_t)(g_i1_cw + I1_ABS_DAY))();
  if (ad < 0 || idade < 0) return 0;
  i1_cupwin_t* w = ((i1_cupwin_t* (*)(uint16_t))(uintptr_t)(g_i1_cw + I1_CUPWIN_OF))(reg);
  if (w && (w->day > ad - idade || (w->day == ad - idade && w->club == club))) return 0;
  if (!w) {
    int* n = (int*)(g_i1_cw + I1_NCUPWIN);
    if (*n < 0 || *n >= I1_CUPWIN_N) return 0;
    w = (i1_cupwin_t*)(g_i1_cw + I1_CUPWIN) + (*n)++;
    w->reg = reg;
  }
  w->day = ad - idade; w->club = club;
  return 1;
}

static unsigned i1_cw_acesso(uint16_t* out, unsigned cap)
{
  const unsigned char* a = g_i1_cw ? *(const unsigned char* const*)(g_i1_cw + I1_ACCESS) : 0;
  size_t na = a ? *(const size_t*)(g_i1_cw + I1_NACCESS) : 0;
  unsigned n = 0;
  if (na > I1_ACCESS_MAX) return 0;
  for (size_t i = 0; i < na; i++) {
    const unsigned char* e = a + 6 * i;
    uint16_t r = *(const uint16_t*)e;
    int skip = !r || e[2] || (e[3] != 3 && e[3] != 4);
    for (unsigned k = 0; k < n && !skip; k++) skip = out[k] == r;
    if (!skip && n < cap) out[n++] = r;
  }
  return n;
}

static unsigned i1_ft_fontes(uint16_t* out, unsigned cap)
{
  int nl = g_i1_cw ? *(const int*)(g_i1_cw + I1_NLPRE) : 0;
  const unsigned char* l = g_i1_cw + I1_LPRE;
  unsigned n = 0;
  if (nl > I1_LPRE_MAX) nl = 0;
  for (int i = 0; i < nl; i++) {
    const unsigned char* p = l + (size_t)i * I1_LPRE_SIZE;
    unsigned ties = *(const uint16_t*)(p + 6);
    for (unsigned j = 0; ties <= I1_LPRE_MAX && j < 2 * ties; j++)
      for (int e = 0; e < 2; e++) {
        uint16_t r = e ? ((const uint16_t*)(p + 0x6c))[j] : p[0x4c + j] ? ((const uint16_t*)(p + 0xc))[j] : 0;
        int skip = !r || r > 1023;
        for (int k = 0; k < nl && !skip; k++) skip = r == *(const uint16_t*)(l + (size_t)k * I1_LPRE_SIZE);
        for (unsigned k = 0; k < n && !skip; k++) skip = out[k] == r;
        if (!skip && n < cap) out[n++] = r;
      }
  }
  return n;
}

static void i1_ft_reter(const uint16_t* ids, int n)
{
  int d = today(), ad = abs_day(), newyear = d >= NEWYEAR_FROM || d <= NEWYEAR_TO;
  if (!g_i1_cw || d < 0 || (!newyear && (d < 140 || d > 230))) return;
  uint16_t reg[4 * I1_LPRE_MAX * I1_LPRE_MAX];
  unsigned nf = i1_ft_fontes(reg, sizeof reg / sizeof *reg);
  for (unsigned i = 0; i < nf; i++) {
    int closing = 0;
    for (int j = 0; j < n && !newyear && !closing; j++) closing = ids[j] == reg[i];
    if (!closing) closing = season_played(reg[i]);
    if (closing && keep_final(reg[i], d, ad) > 0)
      logf("fl26brasil: reg %u -- final table kept for fl26swiss's pre-rounds (day %d) (B-05)", (unsigned)reg[i], d);
  }
}

static int i1_ft_publicar(const final_t* f, int idade)
{
  int ad = ((int (*)(void))(uintptr_t)(g_i1_cw + I1_ABS_DAY))();
  if (ad < 0 || idade < 0 || !f->n || f->n > 40) return 0;
  ((void (*)(void))(uintptr_t)(g_i1_cw + I1_STATE_SYNC))();
  int* nf = (int*)(g_i1_cw + I1_NFINAL);
  i1_final_t* t = (i1_final_t*)(g_i1_cw + I1_FINAL), *w = 0;
  if (*nf < 0 || *nf > I1_FINAL_N) return 0;
  for (int i = 0; i < *nf && !w; i++) if (t[i].reg == f->reg) w = &t[i];
  int dia = ad - (idade < I1_FT_AGE ? idade : I1_FT_AGE - 1);
  int igual = w && w->n == f->n && !memcmp(w->club, f->club, f->n * sizeof *f->club);
  if (w && (igual ? w->day >= dia : w->day > ad - idade)) return 0;
  if (!w) {
    if (*nf >= I1_FINAL_N) return 0;
    w = &t[(*nf)++];
    w->reg = f->reg;
  }
  w->n = f->n; w->day = dia;
  memcpy(w->club, f->club, f->n * sizeof *f->club);
  return igual ? 1 : 2;
}
static void i1_ft_tick(int ad)
{
  uint16_t reg[4 * I1_LPRE_MAX * I1_LPRE_MAX];
  unsigned nf = i1_ft_fontes(reg, sizeof reg / sizeof *reg);
  for (unsigned i = 0; i < nf; i++) {
    final_t* f = final_of(reg[i]);
    if (!f) continue;
    int idade = ad - f->day, kd = f->day % 365, ny = kd >= NEWYEAR_FROM || kd <= NEWYEAR_TO;
    if (idade < 0 || idade >= (ny ? I1_FT_NY : I1_FT_AGE)) continue;
    if (i1_ft_publicar(f, idade) == 2)
      logf("fl26brasil: reg %u final table (%u clubs, 1st %08x), kept %d day(s) ago, given to fl26swiss's pre-rounds (B-05)",
           (unsigned)reg[i], (unsigned)f->n, f->club[0], idade);
  }
}

int fl26_swiss_pe1_fechamento(int ano, uint32_t* ids, int cap);
int fl26_swiss_ven_elite(int ano, uint32_t* ids, int n);
int fl26_swiss_ec27_fechamento(int ano, uint32_t* out, int cap);
int fl26_swiss_ur1_fechamento(int ano, uint32_t* out, int cap);
int fl26_swiss_col_liga_fechamento(int ano, uint32_t* out, int cap);
int fl26_swiss_lpf_fechamento(int ano, uint32_t* saida, int cap);
typedef int (*i1_fecho_t)(int, uint32_t*, int);
static const struct { uint16_t reg; uint8_t cap; i1_fecho_t fecho; } I1_CN[] = {
  {226, 18, fl26_swiss_pe1_fechamento},
  {228,  6, fl26_swiss_ven_elite},
  {224, 18, fl26_swiss_ec27_fechamento},
  {227, 20, fl26_swiss_ur1_fechamento},
  {119, 22, fl26_swiss_col_liga_fechamento},
  {30,  36, fl26_swiss_lpf_fechamento},
};
#define I1_CN_N (sizeof I1_CN / sizeof *I1_CN)

static int i1_cn_arquivo(const wchar_t* nome)
{
  HMODULE me = 0; wchar_t p[MAX_PATH + 32];
  if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                          (LPCWSTR)(void*)i1_cn_arquivo, &me) || !GetModuleFileNameW(me, p, MAX_PATH)) return 0;
  wchar_t* barra = wcsrchr(p, L'\\');
  if (!barra) return 0;
  wcscpy(barra + 1, nome);
  return GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES;
}

static int i1_cn_desligado(void)
{
  static int v = -1;
  if (v < 0) {
    v = i1_cn_arquivo(L"fl26brasil-campeao.off") ? 1 : i1_cn_arquivo(L"fl26brasil-campeao-arg.off") ? 2 : 0;
    logf("fl26brasil: national champions in front of the continental places -- %s (CAMPEAO-NAC-1212, CAMPEAO-NAC-ARG-1212)",
         v == 1 ? "switched off (fl26brasil-campeao.off)" :
         v ? "on for 226 228 224 227 119, off for 30 (fl26brasil-campeao-arg.off)" : "on for 226 228 224 227 119 30");
  }
  return v;
}

static int i1_cn_ordenar(uint16_t reg, const uint32_t* cab, unsigned nc)
{
  int* nf = (int*)(g_i1_cw + I1_NFINAL);
  i1_final_t* t = (i1_final_t*)(g_i1_cw + I1_FINAL), *w = 0;
  if (*nf < 0 || *nf > I1_FINAL_N) return 0;
  for (int i = 0; i < *nf && !w; i++) if (t[i].reg == reg) w = &t[i];
  if (!w || !w->n || w->n > 40 || nc > w->n) return w ? -1 : 0;
  uint32_t novo[40]; unsigned k = 0;
  for (unsigned c = 0; c < nc; c++) {
    unsigned j = 0;
    while (j < w->n && (w->club[j] >> 14) != cab[c]) j++;
    if (j == w->n) return -1;
    novo[k++] = w->club[j];
  }
  for (unsigned j = 0; j < w->n; j++) {
    int cabeca = 0;
    for (unsigned c = 0; c < nc; c++) cabeca |= (w->club[j] >> 14) == cab[c];
    if (!cabeca) novo[k++] = w->club[j];
  }
  if (!memcmp(novo, w->club, w->n * sizeof *novo)) return 0;
  memcpy(w->club, novo, w->n * sizeof *novo);
  return 1;
}
static void i1_campeao_nacional(void)
{
  static uint32_t guardado[I1_CN_N][2]; static unsigned nguardado[I1_CN_N]; static int ano_guardado[I1_CN_N];
  static int disse[I1_CN_N];
  int d = today();
  if (d < 0 || (d < NEWYEAR_FROM + 20 && d > 60) || i1_cn_desligado() == 1) return;

  int gd = game_date();
  if (gd < 0) return;
  int ano = gd / 365 - (d <= 60);
  ((void (*)(void))(uintptr_t)(g_i1_cw + I1_STATE_SYNC))();
  for (unsigned i = 0; i < I1_CN_N; i++) {
    if (I1_CN[i].reg == 30 && i1_cn_desligado() == 2) continue;
    uint32_t ids[40] = {0}, cab[2]; unsigned nc = 0;
    int n = I1_CN[i].fecho(ano, ids, I1_CN[i].cap);
    for (int j = 0; j < 2 && j < n; j++)
      if (ids[j] && ids[j] <= 0x3ffffu && !(nc && cab[0] == ids[j])) cab[nc++] = ids[j];
    if (nc) { memcpy(guardado[i], cab, sizeof cab); nguardado[i] = nc; ano_guardado[i] = ano; }
    else if (ano_guardado[i] == ano && nguardado[i]) { nc = nguardado[i]; memcpy(cab, guardado[i], sizeof cab); }
    if (!nc) continue;
    int r = i1_cn_ordenar(I1_CN[i].reg, cab, nc);
    if (r > 0)
      logf("fl26brasil: reg %u final table reordered for continental access, champion %u first, %u second (CAMPEAO-NAC-1212)",
           (unsigned)I1_CN[i].reg, cab[0], nc > 1 ? cab[1] : 0);
    else if (r < 0 && disse[i] != ano + 1) {
      disse[i] = ano + 1;
      logf("fl26brasil: reg %u -- champion %u of %d not in instance 1's table; continental order left as it is (CAMPEAO-NAC-1212)",
           (unsigned)I1_CN[i].reg, cab[0], ano);
    }
  }
}

static void i1_vencedores_tick(int depois)
{
  static int feito[2] = { -1, -1 };
  int ad = abs_day();
  if (!g_i1_cw || ad < 0 || feito[depois] == ad) return;
  feito[depois] = ad;
  uint16_t reg[2 * I1_LPRE_MAX * I1_LPRE_MAX];
  unsigned n = i1_cw_fontes(reg, sizeof reg / sizeof *reg);
  for (unsigned i = 0; i < n; i++) {
    cupwin_t* k = cupwin_of(reg[i]);
    if (depois) {

      uint32_t c = ccup_ko_winner(reg[i]);
      if ((c >> 14) && !(k && same_club(k->club, c) && ad >= k->day && ad - k->day < I1_CW_KEEP)) {
        if (!k && g_ncupwin < CUPWIN_MAX) k = &g_cupwin[g_ncupwin++];
        if (k) {
          *k = (cupwin_t){ .reg = reg[i], .day = ad, .club = c };
          logf("fl26brasil: cup reg %u won by %08x (day %d), kept for the swiss's pre-rounds (B-05)",
               (unsigned)reg[i], c, today());
          state_store();
        }
      }
    }
    if (k && ad >= k->day && ad - k->day < I1_CW_AGE && i1_cw_publicar(reg[i], k->club, ad - k->day))
      logf("fl26brasil: cup reg %u winner %08x, kept %d day(s) ago, given to the swiss's keeps (B-05)",
           (unsigned)reg[i], k->club, ad - k->day);
  }
  n = i1_cw_acesso(reg, sizeof reg / sizeof *reg);
  for (unsigned i = 0; i < n; i++) {
    cupwin_t* k = cupwin_of(reg[i]);
    uint32_t club = k ? k->club : 0; int dia = k ? k->day : 0;

    final_t* f = final_of(reg[i]);
    if (f && f->n == 2 && f->club[0] && f->club[0] <= 0x3ffffu && (!(club >> 14) || f->day > dia)) {
      club = canon_club(f->club[0] << 14); dia = f->day;
    }
    if ((club >> 14) && ad >= dia && ad - dia < I1_FT_AGE && i1_cw_publicar(reg[i], club, ad - dia))
      logf("fl26brasil: cup reg %u winner %08x, kept %d day(s) ago, given to the swiss's Libertadores access (VAGA-LIB-1112)",
           (unsigned)reg[i], club, ad - dia);
  }
  if (!depois) { i1_ft_tick(ad); i1_campeao_nacional(); }
}
