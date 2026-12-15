static void janela_desvia(uint16_t id, vec_t* v)
{
  size_t n = v && v->b && v->e >= v->b ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  if (!n || nt_reg(id)) return;
  date_t* r = (date_t*)v->b;
  static const int PASSO[] = { -1, 1, -2, 2, -3, 3 };
  char buf[120]; size_t bl = 0; buf[0] = 0; int moved = 0, stuck = 0, tight = 0;
  for (size_t j = 0; j < n; j++) {
    const int d = (int)r[j].day;
    if (r[j].day >= 365 || !JANELA_FIM(d)) continue;
    int ant = -1000, prox = 1000;
    for (size_t q = 0; q < n; q++) {
      const int e = (int)r[q].day;
      if (r[q].day >= 365 || e == d) continue;
      if (e < d && e > ant) ant = e;
      if (e > d && e < prox) prox = e;
    }

    int to = -1, melhor = -1, mg = 0;
    for (int folga = BR_MIN_MATCH_GAP; folga >= 2 && to < 0; folga--) {
      const int g1 = d - ant < folga ? d - ant : folga, g2 = prox - d < folga ? prox - d : folga;
      for (unsigned k = 0; k < sizeof PASSO / sizeof *PASSO && to < 0; k++) {
        const int c = d + PASSO[k];
        if (c >= 0 && c < 365 && !JANELA_FIM(c) && c - ant >= g1 && prox - c >= g2) to = c;
      }
    }
    if (to < 0) for (unsigned k = 0; k < sizeof PASSO / sizeof *PASSO; k++) {
      const int c = d + PASSO[k], g = c - ant < prox - c ? c - ant : prox - c;
      if (c >= 0 && c < 365 && !JANELA_FIM(c) && g >= 1 && g > mg) { mg = g; melhor = c; }
    }
    if (to < 0 && melhor >= 0) { to = melhor; tight++; }
    if (to < 0) { stuck++; continue; }
    for (size_t q = 0; q < n; q++) if (q != j && (int)r[q].day == d && r[q].round == r[j].round) r[q].day = (uint32_t)to;
    r[j].day = (uint32_t)to; moved++;
    if (bl + 12 < sizeof buf) bl += (size_t)snprintf(buf + bl, sizeof buf - bl, " %d->%d", d, to);
  }
  if (moved || stuck)
    logf("fl26brasil: reg %u -- %d date(s) moved off the transfer window's last day (HI-JANELA-DIA)%s%s%s", (unsigned)id,
         moved, buf, tight ? ", one a day from a neighbour: no step keeps two" : "",
         stuck ? ", some left: no day near between its neighbours" : "");
}

#define I1_JAN_SLOT 0x7b5c8
#define I1_JAN_NQ 0x29a2a0
#define I1_JAN_NNQ 0x29a298
#define I1_JAN_QR 0x25c21
typedef uint64_t (*i1_date_fn)(uint64_t, void*);
static i1_date_fn g_i1_jan_date;
static void i1_jan_semeia(unsigned char* s)
{
  uint16_t* q = (uint16_t*)(s + I1_JAN_NQ);
  int* n = (int*)(s + I1_JAN_NNQ);
  static const uint16_t DIAS[] = { 30, 242 };
  for (unsigned k = 0; k < 2; k++) {
    int i = 0;
    while (i < *n && q[i] != DIAS[k]) i++;
    if (i == *n && *n >= 0 && *n < 160) q[(*n)++] = DIAS[k];
  }
}
static unsigned char* g_i1_jan;
static uint64_t i1_jan_date(uint64_t reg, void* vec)
{
  uint64_t rv = g_i1_jan_date(reg, vec);
  i1_jan_semeia(g_i1_jan);
  return rv;
}
static const unsigned char I1_JAN_QR_ANTES[17] = {0,0,0,0, 0,0, 0,0,0, 0,0,0,
                                                  0,0,0,0,0};
static const unsigned char I1_JAN_QR_DEPOIS[17] = {0,0,0,0, 0,0, 0,0,0, 0,0,
                                                   0,0,0,0, 0,0};

static int i1_jan_install(unsigned char* s)
{
  static const unsigned char at_slot[7] = {0,0,0,0,0,0,0};
  static const unsigned char at_call[6] = {0,0,0,0,0,0};
  static const unsigned char at_nnq[6] = {0,0,0,0,0,0};
  static const unsigned char at_nq[7] = {0,0,0,0,0,0,0};
  static const unsigned char at_cap[6] = {0,0,0,0,0,0};
  if (!s) return 0;
  const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
  i1_date_fn* slot = (i1_date_fn*)(s + I1_JAN_SLOT);
  unsigned char* qr = s + I1_JAN_QR;
  if (nt->OptionalHeader.SizeOfImage != 0x555000 || memcmp(s + 0x354d7, at_slot, 7) || memcmp(s + 0x204ff, at_call, 6) ||
      memcmp(s + 0x20714, at_nnq, 6) || memcmp(s + 0x2071a, at_nq, 7) || memcmp(s + 0x2078e, at_cap, 6) || !*slot ||
      (memcmp(qr, I1_JAN_QR_ANTES, 17) && memcmp(qr, I1_JAN_QR_DEPOIS, 17)))
    return 0;
  if (memcmp(qr, I1_JAN_QR_DEPOIS, 17)) {
    DWORD old, ignored;
    if (!VirtualProtect(qr, 17, PAGE_EXECUTE_READWRITE, &old)) return 0;
    memcpy(qr, I1_JAN_QR_DEPOIS, 17);
    VirtualProtect(qr, 17, old, &ignored);
    FlushInstructionCache(GetCurrentProcess(), qr, 17);
  }
  g_i1_jan = s;
  if (*slot != i1_jan_date) { g_i1_jan_date = *slot; *slot = i1_jan_date; }
  i1_jan_semeia(s);
  return 1;
}
static void i1_jan_instalar(unsigned char* s)
{
  if (i1_jan_install(s))
    logf("fl26brasil: transfer window -- swiss 0.4.1b keeps days 30 and 242 clear (window days of B254, qualifying "
         "rounds off 242) (HI-JANELA-DIA)");
  else
    logf("fl26brasil: transfer window -- swiss build not recognised; days 30 and 242 NOT kept clear by it (HI-JANELA-DIA)");
}
