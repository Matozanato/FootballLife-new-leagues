#ifndef LISTAS_INTERNAS_H
#define LISTAS_INTERNAS_H

#define INTERNAS_CASA_PRIMEIRA 64440u
#define INTERNAS_CASA_ULTIMA   64461u
static const uint16_t internas_fases[] = {
  1054, 2078,
  1083, 2107,
  57344,
  63001, 64024,
  64130,
  1357, 2381, 3405,
  1359,
  26624, 64120, 64121,
  28672, 30720, 32768,
  160, 161,
  2174, 3198, 4222,
  1364, 2388, 3412,
  58368, 59392, 60416, 61440, 63089, 63090, 63091, 63092, 63093, 63094,
  64113, 64114, 64115, 64116, 64117, 64118,
  24576,
  1091,
  3140, 4164, 5188,
  1349,
  1362, 1744,
  1363, 2387, 3411, 4435, 5459,
  1451, 2475, 3499, 4523, 5547,
};

static const uint16_t internas_pais[] = { 64281, 63257, 63258, 63259 };

#define INTERNAS_RECEITA_MAX 512
static uint16_t internas_receita[INTERNAS_RECEITA_MAX];
static int internas_nreceita;
__declspec(dllexport) int fl26_swiss_lista_fora(const uint32_t* v, int n)
{
  internas_nreceita = 0;
  for (int i = 0; v && i < n && internas_nreceita < INTERNAS_RECEITA_MAX; i++)
    if (v[i] && v[i] < 0xffff) internas_receita[internas_nreceita++] = (uint16_t)v[i];
  logf("fl26swiss: Competition Info -- %d recipe regulation(s) left out of the lists (lpoculta)", internas_nreceita);
  return internas_nreceita;
}

static int internas_oculta(uint16_t rid)
{
  if (rid >= INTERNAS_CASA_PRIMEIRA && rid <= INTERNAS_CASA_ULTIMA) return 1;
  for (unsigned i = 0; i < sizeof internas_fases / sizeof *internas_fases; i++)
    if (internas_fases[i] == rid) return 1;
  for (int i = 0; i < internas_nreceita; i++)
    if (internas_receita[i] == rid) return 1;
  return 0;
}

static void internas_filtrar(uint16_t** vec, uintptr_t caller)
{
  if (!vec || !vec[0] || vec[1] <= vec[0]) return;
  uint16_t pais = 0xffff;
  for (unsigned i = 0; i < sizeof internas_pais / sizeof *internas_pais && pais == 0xffff; i++)
    for (const uint16_t* p = vec[0]; p < vec[1]; p++) if (*p == internas_pais[i]) { pais = *p; break; }
  uint16_t *in = vec[0], *out = vec[0], *end = vec[1];
  uint16_t fora[24]; int n = 0;
  for (; in < end; in++) {
    int pa = 0;
    for (unsigned i = 0; i < sizeof internas_pais / sizeof *internas_pais; i++) pa |= *in == internas_pais[i];
    if (internas_oculta(*in) || (pa && *in != pais)) { if (n < 24) fora[n] = *in; n++; continue; }
    *out++ = *in;
  }
  if (!n) return;
  vec[1] = out;
  static int said;
  if (said++ < 12) {
    char line[160]; int o = 0;
    for (int i = 0; i < n && i < 24 && o < 150; i++) o += snprintf(line + o, sizeof line - o, " %u", (unsigned)fora[i]);
    logf("fl26swiss: Competition Info (caller +%llx) -- %d internal regulation(s) left out:%s",
         (unsigned long long)(caller - g_base), n, line);
  }
}

static int lote2_lista(uint16_t* dst, int cap, const uint32_t* v, int n)
{
  int k = 0;
  for (int i = 0; v && i < n && k < cap; i++) if (v[i] && v[i] < 0xffff) dst[k++] = (uint16_t)v[i];
  return k;
}

#define LPMENU_MAX 64
static uint16_t lpmenu_regs[LPMENU_MAX];
static int lpmenu_n;
static uint16_t g_lph_menu_reg = 0xffff;
__declspec(dllexport) int fl26_swiss_lista_menu(const uint32_t* v, int n)
{
  lpmenu_n = lote2_lista(lpmenu_regs, LPMENU_MAX, v, n);
  logf("fl26swiss: Competition Info -- %d regulation(s) with a menu of their own (lpmenu)", lpmenu_n);
  return lpmenu_n;
}
static int lpmenu_tem(uint16_t reg)
{
  for (int i = 0; reg != 0xffff && i < lpmenu_n; i++) if (lpmenu_regs[i] == reg) return 1;
  return 0;
}

static int lph_no_menu(int i, uint32_t comp)
{
  if (reg_comp(g_lph[i].host) != comp) return 0;
  return !lpmenu_tem(g_lph_menu_reg) || g_lph[i].host == g_lph_menu_reg;
}

static int lpmenu_grupos(uint16_t liga)
{
  if (!lpmenu_tem(g_lph_menu_reg) || liga == g_lph_menu_reg) return 1;
  for (int i = 0; i < g_nlph; i++) if (g_lph[i].host == g_lph_menu_reg && g_lph[i].reg == liga) return 1;
  return 0;
}

static void lpmenu_liga(uint16_t* slot)
{
  if (!slot || !lpmenu_tem(g_lph_menu_reg) || g_lph_pick >= 0 || (g_lph_std >= 0xfffd && g_lph_std != 0xffff)) return;
  uint16_t want = g_lph_std != 0xffff && g_lph_std != 0xfffe ? g_lph_std : g_lph_std == 0xffff ? g_lph_menu_reg : 0xffff;
  if (want == 0xffff || *slot == want || reg_comp(*slot) != g_lph_comp) return;
  static int said = 0;
  if (said++ < 8) logf("fl26swiss: lpmenu -- the menu's league %u -> %u", (unsigned)*slot, (unsigned)want);
  *slot = want;
}

static int lph_tabela_propria(int i)
{
  uint16_t rid = g_lph[i].reg;
  if (!internas_oculta(rid) && rid != g_lph[i].host) return 0;
  unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(rid);
  return t && *(const uint32_t*)(t + 0x3c0) > 0;
}

#define LPH_GEN_K0 46u
#define LPH_GEN_K1 60u
static uint16_t lph_gen_regs[LPH_GEN_MAX];
static int lph_gen_n;
static int lph_gen_cp(uint16_t reg)
{
  if (!reg || reg == 0xffff) return -1;
  for (int i = 0; i < lph_gen_n; i++) if (lph_gen_regs[i] == reg) return LPH_GEN_CP + i;

  int fase = 0, oculta = internas_oculta(reg);
  for (int i = 0; i < g_nlph && !fase; i++)
    fase = g_lph[i].reg == reg && g_lph[i].host != reg && (g_lph[i].text == 1 || g_lph[i].text == 2) &&
           (oculta || (reg_comp(reg) != 0xffffffffu && reg_comp(g_lph[i].host) == reg_comp(reg)));
  if (!fase || lph_gen_n == LPH_GEN_MAX) return -1;
  for (int k = 0; k < g_nccup; k++) if (g_ccup[k].ko == reg) return -1;
  int rodadas = 0;
  for (uint32_t k = LPH_GEN_K0; k <= LPH_GEN_K1 && !rodadas; k++) rodadas = ko_slots(ko_round(reg, k)) > 0;
  if (!rodadas) return -1;
  lph_gen_regs[lph_gen_n] = reg;
  logf("fl26swiss: lphase -- generic knockout pages for reg %u (cp %d)", (unsigned)reg, LPH_GEN_CP + lph_gen_n);
  return LPH_GEN_CP + lph_gen_n++;
}
static uint16_t lph_gen_reg(int cp)
{
  int i = cp - LPH_GEN_CP;
  return i >= 0 && i < lph_gen_n ? lph_gen_regs[i] : 0xffff;
}
static int lph_gen_entries(int cp, uint16_t* reg, uint8_t* kind, uint8_t* round, int max)
{
  uint16_t r0 = lph_gen_reg(cp);
  int n = 0, ano = orc_cal_year();
  for (uint32_t k = LPH_GEN_K0; r0 != 0xffff && k <= LPH_GEN_K1 && n < max; k++) {
    unsigned char* rnd = ko_round(r0, k);
    if (ko_slots(rnd) < 1) continue;
    const unsigned char* m = ko_slot_match(rnd, 0, 0);
    if (!m || *(const uint16_t*)(m + 4) != r0 || *(const uint16_t*)(m + 8) != ano) continue;
    reg[n] = r0; kind[n] = (uint8_t)k; round[n] = (uint8_t)n; n++;
  }
  return n;
}

static const char* lph_gen_titulo(uint16_t reg, uint32_t kind)
{
  if (lph_gen_cp(reg) < 0 || kind < LPH_GEN_K0 || kind > LPH_GEN_K1) return 0;
  if (reg == 34816 && kind == 55) return "Etapa Final";
  int t = ko_slots(ko_round(reg, kind)), prox = kind < LPH_GEN_K1 ? ko_slots(ko_round(reg, kind + 1)) : 0;
  if (reg == 34816 && kind == 54) prox = 0;
  if (prox > t && t > 0) return "Fase preliminar";
  return t == 1 ? "Final" : t == 2 ? "Semifinal" : t == 4 ? "Quartas de final" : t == 8 ? "Oitavas de final"
       : t == 16 ? "16avos de final" : t == 32 ? "32avos de final" : 0;
}

#define ORDEM_MAX 512
static uint16_t ordem_regs[ORDEM_MAX];
static int ordem_n;
__declspec(dllexport) int fl26_swiss_lista_ordem(const uint32_t* v, int n)
{
  ordem_n = lote2_lista(ordem_regs, ORDEM_MAX, v, n);
  logf("fl26swiss: Competition Info -- order of %d entries (lpordem)", ordem_n);
  return ordem_n;
}
static int ordem_rank(uint16_t reg, uint32_t comp)
{
  for (int i = 0; i < ordem_n; i++) if (ordem_regs[i] == reg) return i;
  if (reg == 0xffff && comp != 0xffffffffu)
    for (int i = 0; i < ordem_n; i++) if (reg_comp(ordem_regs[i]) == comp) return i;
  return -1;
}

static void ordem_permutar(int n, const int* rank, int* idx)
{
  int k = 0;
  for (int r = 0; r < ordem_n; r++) for (int i = 0; i < n; i++) if (rank[i] == r) idx[k++] = i;
  for (int i = 0; i < n; i++) if (rank[i] < 0) idx[k++] = i;
}
static void ordem_vetor(uint16_t** vec)
{
  if (!ordem_n || !vec || !vec[0] || vec[1] <= vec[0] || vec[1] - vec[0] > 256) return;
  int n = (int)(vec[1] - vec[0]), rank[256], idx[256], any = 0;
  uint16_t tmp[256];
  for (int i = 0; i < n; i++) { rank[i] = ordem_rank(vec[0][i], 0xffffffffu); any |= rank[i] >= 0; tmp[i] = vec[0][i]; }
  if (!any) return;
  ordem_permutar(n, rank, idx);
  for (int i = 0; i < n; i++) vec[0][i] = tmp[idx[i]];
}
static void ordem_linhas(br_menu_row** rows)
{
  if (!ordem_n || !rows || !rows[0] || rows[1] <= rows[0] || rows[1] - rows[0] > 256) return;
  int n = (int)(rows[1] - rows[0]), rank[256], idx[256], any = 0;
  static br_menu_row tmp[256];
  for (int i = 0; i < n; i++) { rank[i] = ordem_rank(rows[0][i].reg, rows[0][i].comp); any |= rank[i] >= 0; tmp[i] = rows[0][i]; }
  if (!any) return;
  ordem_permutar(n, rank, idx);
  for (int i = 0; i < n; i++) rows[0][i] = tmp[idx[i]];
  static int said = 0;
  if (said++ < 6) logf("fl26swiss: Competition Info -- detailed list put in the recipe's order (%d entries)", n);
}

#define LPH_CONJ_MAX 16
static const char* lpn_name(uint16_t reg);
static int lph_conj_t(uint8_t t) { return (t & 15) == 6 || (t & 15) == 7; }
static uint8_t g_lph_conj, g_lph_conj_map[32];

static int lph_conj_ligas(uint8_t t, uint16_t* out, int cap)
{
  int n = 0, ano = orc_cal_year();
  for (int i = 0; i < g_nlph && n < cap; i++) {
    if (g_lph[i].text != t) continue;
    uint16_t reg = g_lph[i].reg;
    unsigned char* rec = get_rec(reg);
    if (!rec || *(const uint16_t*)(rec + 0x2fc) != ano || !rec_count(rec)) continue;
    unsigned char* tb = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg);
    if (tb && *(const uint32_t*)(tb + 0x3c0)) out[n++] = reg;
  }
  return n;
}
static uint16_t lph_conj_reg(int cp)
{
  uint8_t t = (uint8_t)(((cp - LPH_CONJ_CP) << 4) | 7);
  for (int i = 0; i < g_nlph; i++) if (g_lph[i].text == t) return g_lph[i].reg;
  return 0xffff;
}

static int lph_conj_entries(int cp, uint16_t* reg, uint8_t* kind, uint8_t* round, int max)
{
  uint8_t t = (uint8_t)(((cp - LPH_CONJ_CP) << 4) | 7);
  int n = 0, ano = orc_cal_year();
  for (int i = 0; i < g_nlph && n < max; i++) {
    if (g_lph[i].text != t) continue;
    uint16_t r0 = g_lph[i].reg;
    int sub = br_cp_of(r0), m = 0;
    if (sub >= 0 && !(sub >= LPH_CONJ_CP && sub < LPH_CONJ_CP + LPH_CONJ_MAX))
      m = br_cp_entries(sub, reg + n, kind + n, round + n, max - n);
    else
      for (uint32_t k = LPH_GEN_K0; k <= LPH_GEN_K1 && n + m < max; k++) {
        unsigned char* rnd = ko_round(r0, k);
        if (ko_slots(rnd) < 1) continue;
        const unsigned char* mt = ko_slot_match(rnd, 0, 0);
        if (!mt || *(const uint16_t*)(mt + 4) != r0 || *(const uint16_t*)(mt + 8) != ano) continue;
        reg[n + m] = r0; kind[n + m] = (uint8_t)k; m++;
      }
    for (int k = 0; k < m; k++) round[n + k] = (uint8_t)(n + k);
    n += m;
  }
  if (n == max) { static int said = 0; if (said++ < 4) logf("fl26swiss: lphase -- set %d: pages cut at %d", cp - LPH_CONJ_CP, max); }
  return n;
}

static void lph_conj_escolha(int lidx)
{
  g_lph_conj = g_lph_std == 0xfffd && lidx >= 0 && lidx < 32 ? g_lph_conj_map[lidx] : 0;
}

static const char* lph_conj_titulo(uint16_t reg, uint32_t kind)
{
  int dentro = 0;
  for (int i = 0; i < g_nlph && !dentro; i++) dentro = g_lph[i].reg == reg && (g_lph[i].text & 15) == 7;
  if (!dentro) return 0;
  int t = ko_slots(ko_round(reg, kind)), prox = ko_slots(ko_round(reg, kind + 1));
  if (reg == 34816 && kind == 55) return "Etapa Final";
  if (reg == 34816 && kind == 54) prox = 0;
  const char* rodada = prox > t && t > 0 ? "Fase preliminar" : t == 1 ? "Final" : t == 2 ? "Semifinal" : t == 4 ? "Quartas de final"
                     : t == 8 ? "Oitavas de final" : t == 16 ? "16avos de final" : "Eliminatórias";
  static char buf[96];
  char lugar[64]; snprintf(lugar, sizeof lugar, "%s", lpn_name(reg));
  char* p = strstr(lugar, " \xc2\xb7 ");
  if (p) *p = 0;
  snprintf(buf, sizeof buf, "%s \xc2\xb7 %s", lugar, rodada);
  return buf;
}

#define HOM0146_LOTE4 1
static int g_in_cimenu2;

static uint16_t g_fase_pendente = 0xffff;
static uint32_t g_fase_comp = 0xffffffffu;
static void lph_fase_limpa(void) { g_fase_pendente = 0xffff; g_fase_comp = 0xffffffffu; }

static void lph_fase_menu(uint32_t comp) { if (comp != g_fase_comp) lph_fase_limpa(); }

static void lph_fase_escolha(void)
{
  lph_fase_limpa();
  uint16_t f = g_lph_std;
  if (f >= 0xfffd) return;
  for (int i = 0; i < g_nlph; i++)

    if (g_lph[i].reg == f && g_lph[i].text == 5 && reg_comp(g_lph[i].host) == g_lph_comp) {
      unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(f);
      if (t && *(const uint32_t*)(t + 0x3c0)) { g_fase_pendente = f; g_fase_comp = g_lph_comp; }
      return;
    }
}

static uint16_t lph_fase_espia(uint16_t reg)
{
  uint16_t f = g_fase_pendente;
  if (f == 0xffff || reg == f) return 0xffff;
  return reg == 0xffff || reg_comp(reg) == g_fase_comp ? f : 0xffff;
}

static uint16_t lph_fase_pagina(uint16_t reg)
{
  uint16_t f = g_fase_pendente;
  if (f == 0xffff) return 0xffff;
  int mesma = reg == 0xffff || reg == f || reg_comp(reg) == g_fase_comp;
  lph_fase_limpa();
  if (!mesma || reg == f) return 0xffff;
  g_lph_std_tick -= 3600000u;
  return f;
}
#endif
