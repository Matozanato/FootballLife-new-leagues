#define RG_CALL_FIM   0xa9daa2u
#define RG_FIM_RVA    0xa9c6b0u
#define RG_CALL_D190  0xa9da82u
#define RG_D190_RVA   0xa9d190u
#define RG_CALL_N     0xa9d320u
#define RG_ITEM_CTOR  0xa9ad50u
#define RG_ITEM_DTOR  0xa9ae90u
#define RG_ITEM_PUSH  0xa9e2f0u
#define RG_TIT_ESTR   0x20035u
#define RG_ITEM       0x88u
typedef void (*rg_secao_fn)(unsigned char* scr);
typedef void (*rg_item_fn)(void* item);
typedef void (*rg_push_fn)(void* vec, void* item);
typedef void* (*rg_fetch_fn)(void* str, uint64_t id, uint64_t n);
static unsigned char* g_rg_scr;

static int rg_e_estrutura(uint32_t t)
{
  return t == RG_TIT_ESTR || t == 0x3a20014u || t == 0x4b0012u || t == 0x3a2005fu;
}

static uint16_t rg_fase(unsigned char* scr, unsigned kind)
{
  return (uint16_t)((phkind_fn)(uintptr_t)(g_base + PHKIND_RVA))((uint32_t*)(scr + 0x90), kind);
}

static const brreg_t* rg_config(unsigned char* scr, int year)
{
  uint16_t ids[3] = { rg_fase(scr, 3), *(uint16_t*)(scr + 0x94), rg_fase(scr, 2) };
  for (int pass = 0; pass < 2; pass++)
    for (int k = 0; k < 3; k++) {
      if (!ids[k] || ids[k] == 0xffff) continue;
      for (int i = 0; i < brreg_count; i++) {
        const brreg_t* c = &brreg[i];
        if ((pass ? c->league : c->cup) == ids[k] && brreg_in_year(c, year)) return c;
      }
    }
  return 0;
}

static int rg_ref_kind(unsigned ref) { return ref & 0xf000u; }
static int rg_entra(unsigned ref) { return rg_ref_kind(ref) != 0x8000u && rg_ref_kind(ref) != BRREG_LOSER; }
static unsigned rg_entrantes(const brreg_t* c, int f)
{
  unsigned n = 0;
  for (unsigned t = 0; t < c->phases[f].count && t < BRREG_TIES; t++)
    for (int s = 0; s < 2; s++) n += rg_entra(c->phases[f].ref[t][s]);
  return n;
}
static int rg_put(char* o, int n, int cap, const char* fmt, ...)
{
  if (n < 0 || n >= cap) return n;
  va_list ap; va_start(ap, fmt);
  int k = vsnprintf(o + n, (size_t)(cap - n), fmt, ap);
  va_end(ap);
  return k < 0 ? cap : n + k;
}
#define RG_B "\xe3\x83\xbb"
static const char* rg_nome(const brreg_t* c, int f, char* buf)
{
  unsigned n = c->phases[f].count;
  int cadeia = c->phases[c->nphases - 1].count == 1;
  for (int k = f; k + 1 < c->nphases; k++) cadeia &= c->phases[k + 1].count * 2 == c->phases[k].count;
  if (cadeia && n == 1) return "Final";
  if (cadeia && n == 2) return "Semifinal";
  if (cadeia && n == 4) return "Quartas de final";
  if (cadeia && n == 8) return "Oitavas de final";
  if (cadeia && n == 16) return "16 avos de final";
  snprintf(buf, 32, c->active == BRREG_DIRECT ? "%d\xc2\xaa fase" : "%d\xc2\xaa fase do mata-mata", f + 1);
  return buf;
}

static int rg_texto(const brreg_t* c, char* o, int cap)
{
  int n = 0, ng = c->ngroups, total = 0, iguais = 1;
  for (int g = 0; g < ng; g++) { total += c->group_sizes[g]; iguais &= c->group_sizes[g] == c->group_sizes[0]; }
  if (c->active == BRREG_DIRECT) {
    total = 0;
    for (int f = 0; f < c->nphases; f++) total += (int)rg_entrantes(c, f);
    if (!total) return 0;
    n = rg_put(o, n, cap, RG_B "Disputado por %d times no sistema eliminat\xc3\xb3rio.\n", total);
  } else {
    if (!total) return 0;
    unsigned jogos = c->games, intra = 0;
    for (int g = 0; g < ng; g++) intra += c->group_sizes[g] * (c->group_sizes[g] - 1u) / 2;
    if (ng == 1) {
      unsigned por = total ? 2 * jogos / total : 0;
      n = rg_put(o, n, cap, RG_B "Disputado por %d times, todos contra todos", total);
      if (jogos == intra) n = rg_put(o, n, cap, " em turno \xc3\xbanico (%u partidas).\n", por);
      else if (jogos == 2 * intra) n = rg_put(o, n, cap, " em turno e returno (%u partidas).\n", por);
      else n = rg_put(o, n, cap, " (%u partidas).\n", por);
    } else {
      if (iguais) n = rg_put(o, n, cap, RG_B "Disputado por %d times, divididos em %d grupos de %d.\n", total, ng, c->group_sizes[0]);
      else n = rg_put(o, n, cap, RG_B "Disputado por %d times, divididos em %d grupos.\n", total, ng);
      unsigned cruz = 0, por = 2 * jogos / (unsigned)total;
      if (!(ng & 1)) for (int g = 0; g + 1 < ng; g += 2) cruz += (unsigned)c->group_sizes[g] * c->group_sizes[g + 1];
      const char* outro = ng == 2 ? "do outro grupo" : "de outro grupo";
      if (2 * jogos % (unsigned)total) por = 0;
      if (jogos == intra || jogos == 2 * intra) {
        n = rg_put(o, n, cap, RG_B "Na 1\xc2\xaa fase, todos contra todos dentro do grupo, em %s",
                   jogos == intra ? "turno \xc3\xbanico" : "turno e returno");
        n = iguais && por ? rg_put(o, n, cap, " (%u partidas).\n", por) : rg_put(o, n, cap, ".\n");
      } else if (cruz && (jogos == cruz || jogos == 2 * cruz)) {
        n = rg_put(o, n, cap, RG_B "Na 1\xc2\xaa fase, cada time enfrenta os times %s, %s", outro,
                   jogos == cruz ? "s\xc3\xb3 de ida" : "em ida e volta");
        n = por ? rg_put(o, n, cap, " (%u partidas).\n", por) : rg_put(o, n, cap, ".\n");
      } else if (por) n = rg_put(o, n, cap, RG_B "Na 1\xc2\xaa fase, cada time faz %u partidas.\n", por);
      else n = rg_put(o, n, cap, RG_B "1\xc2\xaa fase com %u partidas.\n", jogos);
    }
    if (c->nphases) {
      unsigned q = 0, grupal = 1;
      for (int f = 0; f < c->nphases; f++) {
        q += rg_entrantes(c, f);
        for (unsigned t = 0; t < c->phases[f].count && t < BRREG_TIES; t++)
          for (int s = 0; s < 2; s++)
            if (rg_entra(c->phases[f].ref[t][s])) grupal &= c->phases[f].ref[t][s] < (unsigned)ng * 256u;
      }
      if (ng > 1 && grupal && q % ng == 0) n = rg_put(o, n, cap, RG_B "Os %u primeiros de cada grupo se classificam para o mata-mata.\n", q / ng);
      else if (ng == 1 && grupal) n = rg_put(o, n, cap, RG_B "Os %u primeiros se classificam para o mata-mata.\n", q);
      else n = rg_put(o, n, cap, RG_B "%u times se classificam para o mata-mata.\n", q);
    }
  }
  for (int f = 0; f < c->nphases; f++) {
    const brreg_phase_t* p = &c->phases[f];
    char buf[32];
    n = rg_put(o, n, cap, RG_B "%s: %u %s, %s", rg_nome(c, f, buf), (unsigned)p->count,
               p->count == 1 ? "confronto" : "confrontos", p->second ? "em ida e volta" : "em jogo \xc3\xbanico");
    unsigned e = f ? rg_entrantes(c, f) : 0;
    if (e) n = rg_put(o, n, cap, " (entram %u times)", e);
    if ((p->flags & (BRREG_AGGREGATE | BRREG_POINTS)) && p->second)
      n = rg_put(o, n, cap, "; empate no agregado: avan\xc3\xa7" "a o time de melhor campanha");
    if (p->flags & BRREG_BRONZE) n = rg_put(o, n, cap, "; com disputa de 3\xc2\xba lugar");
    n = rg_put(o, n, cap, ".\n");
  }
  if (n >= cap) n = cap - 1;
  while (n > 0 && o[n - 1] == '\n') n--;
  o[n] = 0;
  return n;
}

static void rg_tirar(unsigned char** v, unsigned char* it)
{
  ((rg_item_fn)(uintptr_t)(g_base + RG_ITEM_DTOR))(it);
  memmove(it, it + RG_ITEM, (size_t)(v[1] - (it + RG_ITEM)));
  v[1] -= RG_ITEM;
}

void rg_fim(unsigned char* scr)
{
  ((rg_secao_fn)(uintptr_t)(g_base + RG_FIM_RVA))(scr);
  int year = orc_cal_year();
  const brreg_t* c = year > 0 ? rg_config(scr, year) : 0;
  static int said = 0;
  if (said < 24) {
    said++;
    logf("fl26brasil: Regras -- comp %u reg %u kind2 %u kind3 %u: %s", *(uint32_t*)(scr + 0x90), *(uint16_t*)(scr + 0x94),
         rg_fase(scr, 2), rg_fase(scr, 3), c ? "brregional, texto do motor" : "nativo");
  }
  if (!c) return;
  char txt[1400];
  int len = rg_texto(c, txt, sizeof txt);
  if (len <= 0) return;
  unsigned char** v = (unsigned char**)(scr + 0x98);
  unsigned char* primeira = 0;
  for (unsigned char* it = v[0]; it && it < v[1];) {
    if (!rg_e_estrutura(*(uint32_t*)it)) { it += RG_ITEM; continue; }
    if (!primeira) { primeira = it; it += RG_ITEM; continue; }
    rg_tirar(v, it);
  }
  if (!primeira) {
    _Alignas(16) unsigned char item[RG_ITEM];
    ((rg_item_fn)(uintptr_t)(g_base + RG_ITEM_CTOR))(item);
    *(uint32_t*)item = RG_TIT_ESTR;
    ((sassign_fn)(uintptr_t)(g_base + STRASSIGN_RVA))(item + 8, txt, (size_t)len);
    ((rg_push_fn)(uintptr_t)(g_base + RG_ITEM_PUSH))(scr + 0x98, item);
    ((rg_item_fn)(uintptr_t)(g_base + RG_ITEM_DTOR))(item);
    return;
  }
  *(uint32_t*)primeira = RG_TIT_ESTR;
  ((sassign_fn)(uintptr_t)(g_base + STRASSIGN_RVA))(primeira + 8, txt, (size_t)len);
}

void rg_d190(unsigned char* scr)
{
  g_rg_scr = scr;
  ((rg_secao_fn)(uintptr_t)(g_base + RG_D190_RVA))(scr);
  g_rg_scr = 0;
}

static unsigned rg_participantes(uint16_t reg)
{
  if (!reg || reg == 0xffff || !orc_owned(reg)) return 0;
  if (reg == brcup.reg && brcup.takeover) return BRCUP_ENTRANTS;
  if (reg == CA_CUP && ca_ativa()) return 64;
  for (int i = 0; i < brreg_count; i++)
    if (brreg[i].cup == reg && brreg_in_year(&brreg[i], orc_cal_year())) {
      unsigned t = 0;
      if (brreg[i].active == BRREG_DIRECT) for (int f = 0; f < brreg[i].nphases; f++) t += rg_entrantes(&brreg[i], f);
      else t = rg_entrantes(&brreg[i], 0);
      return t;
    }
  unsigned char* r = get_rec(reg);
  return r ? *(uint32_t*)(r + 0x30c) & 0x7f : 0;
}

void* rg_n(void* str, uint64_t id, uint64_t n)
{
  if (g_rg_scr) {
    unsigned real = rg_participantes(rg_fase(g_rg_scr, 3));
    if (real && real != (unsigned)n) {
      static int said = 0;
      if (said++ < 12) logf("fl26brasil: Regras -- comp %u: %u participantes (a lista do regulamento tinha %u)",
                            *(uint32_t*)(g_rg_scr + 0x90), real, (unsigned)n);
      n = real;
    }
  }
  return ((rg_fetch_fn)(uintptr_t)(g_base + TEXTFETCH_RVA))(str, id, n);
}

static void rg_instalar(uint64_t base)
{
  int a = call_retarget(base, RG_CALL_FIM, RG_FIM_RVA, (void*)rg_fim);
  int b = call_retarget(base, RG_CALL_D190, RG_D190_RVA, (void*)rg_d190);
  int c = call_retarget(base, RG_CALL_N, TEXTFETCH_RVA, (void*)rg_n);
  logf("fl26brasil: Regras -- texto do motor %s (%d %d %d)", a || b || c ? "NAO instalado em parte" : "instalado", a, b, c);
}
