#define CX_LOG(...) logf(__VA_ARGS__)
#include "cwc_nucleo.h"

#define CX_I1_ACC       0x06d380
#define CX_I1_CALLCLUB  0x007a4a
#define CX_I1_CALLCHAMP 0x007892
#define CX_I1_CLUB      0x046de0
#define CX_I1_CHAMP     0x048770
#define CX_I1_STUB      0x065f40
#define CX_SENT         0xffc0
typedef struct { uint32_t rva; uint8_t n; uint8_t b[40]; } cx_sig_t;
static const cx_sig_t CX_I1_SIG[] = {
  {0x0079f5,34,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
                0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x007a3e,19,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
  {0x007887,20,{0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0}},
};

static const uint8_t CX_I1_TAB[128] = {
  0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0,
  0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0,
  0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0,
  0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0 };
typedef uint32_t (*cx_club_fn)(uint64_t reg, uint64_t rank, const char** how);
typedef int (*cx_champ_fn)(void*, void*, void*, void*);
static cx_club_fn cx_club_orig;
static cx_champ_fn cx_champ_orig;
static uint8_t g_cx_leg[128];
static int g_cx_i1, g_cx_pronto;
static unsigned char* cx_gdraw_next;
static cx_res_t g_cx_res;
static uint32_t g_cx_h[CX_N];
static char g_cx_how[CX_N][72];
static uint32_t g_cx_key;
static int g_cx_gd = -1, g_cx_recarregar = 1, g_cx_janela = -1, g_cx_disse_sem_chave;

static uint32_t cx_i1_club(uint64_t reg, uint64_t rank, const char** how)
{
  unsigned r = (unsigned)reg & 0xffff;
  if (r >= CX_SENT && r < CX_SENT + CX_N) {
    unsigned i = r - CX_SENT;
    if (g_cx_pronto) {
      if ((unsigned)rank != g_cx_leg[4 * i + 2]) return 0;
      *how = g_cx_how[i];
      return g_cx_h[i];
    }
    return cx_club_orig(g_cx_leg[4 * i] | g_cx_leg[4 * i + 1] << 8, rank, how);
  }
  return cx_club_orig(reg, rank, how);
}
static int cx_i1_champ(void* a, void* b, void* c, void* d) { return g_cx_pronto ? 0 : cx_champ_orig(a, b, c, d); }

static int cx_pais_jogo(uint32_t tid)
{
  if (!tid || tid >= (1u << 18)) return -1;
  void* blk = orc_blk();
  return blk ? team_country(blk, canon_club(tid << 14)) : -1;
}

static int cx_ler(const wchar_t* dir, const wchar_t* nome, int so_confed)
{
  wchar_t p[MAX_PATH * 2];
  _snwprintf(p, MAX_PATH * 2, L"%ls\\%ls", dir, nome); p[MAX_PATH * 2 - 1] = 0;
  FILE* f = _wfopen(p, L"rb");
  if (!f) return -1;
  static char l[1 << 18];
  int ruins = 0;
  while (fgets(l, sizeof l, f)) {
    if (so_confed && strncmp(l, "confed ", 7)) continue;
    int e = cx_linha(l);
    if (e && ruins++ < 3) logf("fl26brasil: Club World Cup access -- %ls: line refused (%d): %.60s (ML-CWC)", nome, e, l);
  }
  fclose(f);
  return ruins;
}
static void cx_escrever(unsigned char* p, const void* b, size_t n)
{
  DWORD old, ig;
  if (!VirtualProtect(p, n, PAGE_EXECUTE_READWRITE, &old)) return;
  memcpy(p, b, n);
  VirtualProtect(p, n, old, &ig);
  FlushInstructionCache(GetCurrentProcess(), p, n);
}
static void cx_gdraw(uint64_t id, u32vec* list, uint64_t flag);
static void cx_install(uint64_t base, unsigned char* s)
{
  HMODULE me = 0;
  wchar_t dir[MAX_PATH];
  if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                          (LPCWSTR)(void*)cx_install, &me) || !GetModuleFileNameW(me, dir, MAX_PATH)) return;
  wchar_t* barra = wcsrchr(dir, L'\\');
  if (barra) *barra = 0;
  int r1 = cx_ler(dir, L"fl26cwc.txt", 0), r2 = cx_ler(dir, L"fl26world.txt", 1);
  if (r1 < 0) { logf("fl26brasil: Club World Cup access -- no fl26cwc.txt: instance 1's own access stands (ML-CWC)"); return; }
  if (r1 || r2 || !cx_validar()) {
    logf("fl26brasil: Club World Cup access -- fl26cwc.txt not valid (%d/%d line(s) refused, %d comp(s), %d confed(s)): "
         "instance 1's own access stands (ML-CWC)", r1, r2, g_cx.ncomp, g_cx.nconfed);
    return;
  }
  if (!g_i1_cwc) { logf("fl26brasil: Club World Cup access -- the 32 are not instance 1's (A-01 off): not installed (ML-CWC)"); return; }
  unsigned ok = 0, n = sizeof CX_I1_SIG / sizeof *CX_I1_SIG;
  int tab = 0, folga = 1;
  if (s) {
    const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
    if (nt->OptionalHeader.SizeOfImage > CX_I1_STUB + 32) {
      while (ok < n && !memcmp(s + CX_I1_SIG[ok].rva, CX_I1_SIG[ok].b, CX_I1_SIG[ok].n)) ok++;
      uint8_t t[128]; memcpy(t, CX_I1_TAB, sizeof t);
      tab = !memcmp(s + CX_I1_ACC, t, sizeof t);
      t[4 * 14] = 115;
      tab |= !memcmp(s + CX_I1_ACC, t, sizeof t);
      for (int i = 0; i < 32; i++) folga &= s[CX_I1_STUB + i] == 0;
    }
  }
  if (ok != n || !tab || !folga) {
    logf("fl26brasil: Club World Cup access -- swiss build not recognised (%u of %u site(s), table %s, slack %s): "
         "instance 1's own access stands (ML-CWC)", ok, n, tab ? "ok" : "not as expected", folga ? "free" : "taken");
    return;
  }
  memcpy(g_cx_leg, s + CX_I1_ACC, sizeof g_cx_leg);
  cx_club_orig = (cx_club_fn)(void*)(s + CX_I1_CLUB);
  cx_champ_orig = (cx_champ_fn)(void*)(s + CX_I1_CHAMP);

  uint8_t st[32] = { 0,0,0,0,0,0 }, *q = st + 16;
  uint64_t a = (uint64_t)(uintptr_t)cx_i1_club, b = (uint64_t)(uintptr_t)cx_i1_champ;
  memcpy(st + 6, &a, 8); q[0] = 0xff; q[1] = 0x25; memset(q + 2, 0, 4); memcpy(q + 6, &b, 8);
  cx_escrever(s + CX_I1_STUB, st, sizeof st);
  int32_t r = CX_I1_STUB - (CX_I1_CALLCLUB + 5);
  cx_escrever(s + CX_I1_CALLCLUB + 1, &r, 4);
  r = CX_I1_STUB + 16 - (CX_I1_CALLCHAMP + 5);
  cx_escrever(s + CX_I1_CALLCHAMP + 1, &r, 4);
  uint8_t t[128];
  memcpy(t, g_cx_leg, sizeof t);
  for (int i = 0; i < 32; i++) { uint16_t v = (uint16_t)(CX_SENT + i); memcpy(t + 4 * i, &v, 2); }
  cx_escrever(s + CX_I1_ACC, t, sizeof t);
  int ok_cl = *(int32_t*)(s + CX_I1_CALLCLUB + 1) == CX_I1_STUB - (CX_I1_CALLCLUB + 5) && !memcmp(s + CX_I1_ACC, t, sizeof t);
  int gd = hook_or_chain((unsigned char*)(uintptr_t)(base + GDRAW_RVA), SIG_GDRAW, sizeof SIG_GDRAW, (void*)cx_gdraw, &cx_gdraw_next);
  g_cx_i1 = ok_cl;
  g_cx.on = ok_cl;
  int nh = g_cx.nh;
  logf("fl26brasil: Club World Cup access -- %s: %d comp(s), places UEFA %u CONMEBOL %u AFC %u CAF %u CONCACAF %u OFC %u "
       "host %u, limit %u, OFC by %s, %d history row(s); swiss 0.4.1b places -> this layer, group draw %s (ML-CWC)",
       ok_cl ? "four-year ranking" : "NOT installed (a write was refused)", g_cx.ncomp, g_cx.vagas[2], g_cx.vagas[4],
       g_cx.vagas[3], g_cx.vagas[5], g_cx.vagas[6], g_cx.vagas[7], g_cx.vaga_sede, g_cx.limite,
       g_cx.ofc_ranking ? "ranking" : "latest champion", nh, gd ? "NOT chained (confederations not kept apart)" : "chained");
}

static int cx_caminho(uint32_t car, int C, char* out, int cap)
{
  char d[600];
  if (!fl26_save_dir(d, sizeof d)) return 0;
  if (C) snprintf(out, cap, "%s\\fl27-cwc-%08x-%d.tsv", d, car, C);
  else snprintf(out, cap, "%s\\fl27-cwc-%08x.bin", d, car);
  return 1;
}
static void cx_sincronizar(void)
{
  if (!g_car) state_sync();
  uint32_t k = g_car;
  int gd = game_date();
  if (k == g_cx_key && !g_cx_recarregar) return;
  char p[700];
  FILE* f = k && cx_caminho(k, 0, p, sizeof p) ? fl26_u8open(p, L"rb") : 0;
  int n = cx_ledger_ler(f, k, gd);
  if (f) fclose(f);
  if (!k && !g_cx_disse_sem_chave++) logf("fl26brasil: Club World Cup access -- no career id yet: the ledger lives in memory only (ML-CWC)");
  logf("fl26brasil: Club World Cup access -- career %08x on %d-%03d: %d continental match(es) read back (ML-CWC)", k, gd / 365, gd % 365, n < 0 ? 0 : n);
  g_cx_key = k; g_cx_recarregar = 0;
}

static int g_cx_st[3];
static int cx_varrer(void)
{
  uint32_t cap; const unsigned char* t = car_tabela(&cap);
  if (!t) return -1;
  static cx_jogo_t tab[CX_MAXJ], out[CX_MAXJ + 512]; static uint8_t jog[CX_MAXJ];
  int n = 0;
  for (uint32_t i = 0; i < cap && n < CX_MAXJ; i++) {
    const unsigned char* m = t + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff) continue;
    uint16_t reg = *(const uint16_t*)(m + 4);
    uint8_t x = g_cx_reg[reg];
    if (!x) continue;
    uint16_t y = *(const uint16_t*)(m + 8);
    if (y < 1990 || y > 2200 || m[10] < 1 || m[10] > 12) continue;
    cx_jogo_t* j = &tab[n]; memset(j, 0, sizeof *j);
    j->when = (uint32_t)y * 512u + m[10] * 32u + m[11]; j->reg = reg; j->comp = (uint8_t)((x & 15) - 1); j->tipo = (uint8_t)(x >> 4);
    j->a = *(const uint32_t*)(m + 0x14) >> 14; j->b = *(const uint32_t*)(m + 0x18) >> 14;
    memcpy(j->g, m + 0x1c, 6);
    jog[n++] = (m[7] & 0x40) != 0;
  }
  int no = cx_varredura(tab, jog, n, out, (int)(sizeof out / sizeof *out), g_cx_st);
  char p[700];
  if (no > 0 && g_cx_key && cx_caminho(g_cx_key, 0, p, sizeof p)) {
    FILE* f = fl26_u8open(p, L"ab");
    int w = cx_ledger_escrever(f, g_cx_key, game_date(), out, no);
    if (f) fclose(f);
    if (w != no) logf("fl26brasil: Club World Cup access -- %d of %d record(s) not written to %s (ML-CWC)", no - w, no, p);
  }
  return no;
}
static void cx_tick(void)
{
  if (!g_cx.on) return;
  int gd = game_date();
  if (gd < 0) return;
  if (g_cx_gd >= 0 && gd != g_cx_gd && gd != g_cx_gd + 1) { g_cx_recarregar = 1; g_cx_janela = -1; }
  g_cx_gd = gd;
  car_tick();
  int d = gd % 365, y = gd / 365, jan = d >= 170 && d <= 180 ? y * 2 : d >= 354 ? y * 2 + 1 : -1;
  if (jan < 0 || jan == g_cx_janela) return;
  g_cx_janela = jan;
  cx_sincronizar();
  int r = cx_varrer();
  logf("fl26brasil: Club World Cup access -- %d-%03d: %s %d new continental match(es) in the ledger, %d changed, %d of another "
       "branch dropped, %d held, %d record(s) written (ML-CWC)", y, d, r < 0 ? "no match table;" : "", g_cx_st[0], g_cx_st[1],
       g_cx_st[2], g_cx_nj, r < 0 ? 0 : r);
}

static void cx_traco(int C)
{
  char p[700]; FILE* f = 0;
  if (g_cx_key && cx_caminho(g_cx_key, C, p, sizeof p)) f = fl26_u8open(p, L"wb");
  if (f) fprintf(f, "edicao\tpos\tpote\ttid\tconfed\tassoc\tmetodo\tcomp_origem\tedicao_origem\tpontos\tmelhor\tsaldo\tgols\tciclo\n");
  for (int i = 0; i < g_cx_res.n; i++) {
    const cx_sel_t* s = &g_cx_res.s[i]; char lb[16];
    int ci = cx_comp_idx(s->comp);
    const char* ed = s->E ? cx_rotulo(ci, s->E, lb, sizeof lb) : "-";
    snprintf(g_cx_how[i], sizeof g_cx_how[i], "ML-CWC %s %s, %s %u %s, %d pts", CX_CONF[s->confed & 7], CX_METODO[s->metodo],
             "comp", (unsigned)s->comp, ed, s->pts);
    logf("fl26brasil:   Club World Cup %d place %2d pot %d: %08x (club %u, %s, association %d) %s, comp %u %s, %d pts (best %d, gd %d, gf %d)",
         C, i + 1, s->pote, g_cx_h[i], s->tid, CX_CONF[s->confed & 7], s->pais, CX_METODO[s->metodo], (unsigned)s->comp, ed, s->pts,
         s->best, s->gd, s->gf);
    if (f) fprintf(f, "%d\t%d\t%d\t%u\t%s\t%d\t%s\t%u\t%s\t%d\t%d\t%d\t%d\t%d-%d\n", C, i + 1, s->pote, s->tid, CX_CONF[s->confed & 7],
                   s->pais, CX_METODO[s->metodo], (unsigned)s->comp, ed, s->pts, s->best, s->gd, s->gf, C - 4, C - 1);
  }
  for (int i = 0; i < g_cx_res.nrej; i++) {
    logf("fl26brasil:   Club World Cup %d passed over: club %u (%s) -- %s", C, g_cx_res.rej[i].tid, CX_CONF[g_cx_res.rej[i].confed & 7],
         g_cx_res.rej[i].motivo);
    if (f) fprintf(f, "REJ\t%u\t%s\t%s\n", g_cx_res.rej[i].tid, CX_CONF[g_cx_res.rej[i].confed & 7], g_cx_res.rej[i].motivo);
  }
  if (f) fclose(f);
}

static int cx_campo_pronto(void)
{
  g_cx_pronto = 0;
  if (!g_cx.on || !g_cx_i1 || !g_i1_cwc || !cwc_cycle_year()) return 0;
  unsigned char* rec = get_rec(CWC_REG);
  unsigned char* g0 = get_rec(cwc_rep(0));
  if (rec && g0 && rec_count(rec) == CWC_N && rec_count(g0)) return 0;
  int gd = game_date();
  if (gd < 0) return 0;
  int C = gd / 365 + (gd % 365 >= 182);
  cx_sincronizar();
  cx_varrer();
  if (!cx_classificar(&g_cx_res, C, cx_pais_jogo)) {
    logf("fl26brasil: Club World Cup %d access -- %d of %d places filled (%d simulated edition(s), %d history row(s)): "
         "instance 1's own access stands (ML-CWC)", C, g_cx_res.n, CX_N, g_cx_res.nsim, g_cx_res.nhist_usado);
    return 0;
  }
  for (int i = 0; i < CX_N; i++) {
    g_cx_h[i] = canon_club(g_cx_res.s[i].tid << 14);
    if (g_cx_h[i] >> 14 != g_cx_res.s[i].tid) { logf("fl26brasil: Club World Cup %d access -- club %u has no team record: "
                                                     "instance 1's own access stands (ML-CWC)", C, g_cx_res.s[i].tid); return 0; }
  }
  logf("fl26brasil: Club World Cup %d access -- editions %d..%d: %d simulated, %d history row(s) used, %d left out (the save "
       "played those editions), %d match(es) in the ledger (ML-CWC)", C, C - 4, C - 1, g_cx_res.nsim, g_cx_res.nhist_usado,
       g_cx_res.nhist_ignorado, g_cx_nj);
  cx_traco(C);
  g_cx_pronto = 1;
  return 1;
}
static void cx_campo_fim(void)
{
  unsigned char* rec = get_rec(CWC_REG);
  unsigned n = rec ? rec_count(rec) : 0, nossos = 0;
  for (unsigned i = 0; i < n && rec; i++)
    for (int k = 0; k < CX_N; k++) nossos += rec_clubs(rec)[i] >> 14 == g_cx_res.s[k].tid;
  logf("fl26brasil: Club World Cup %d access -- reg 1 holds %u club(s), %u of them the field (ML-CWC)", g_cx_res.C, n, nossos);
  g_cx_pronto = 0;
}
static void cx_gdraw(uint64_t id, u32vec* list, uint64_t flag)
{
  ((gdraw_fn)(uintptr_t)cx_gdraw_next)(id, list, flag);
  if ((uint16_t)id != CWC_REG || !g_cx_pronto) return;
  uint32_t sorteio[CX_N]; int gr[CX_GRUPOS][4], um_por_pote, k = 0;
  for (int g = 0; g < CX_GRUPOS; g++) {
    unsigned char* rg = get_rec(cwc_rep(g));
    if (!rg || rec_count(rg) != 4) { logf("fl26brasil: Club World Cup -- group %c not of 4 after the draw: left as drawn (ML-CWC)", 'A' + g); return; }
    for (int j = 0; j < 4; j++) sorteio[k++] = rec_clubs(rg)[j] >> 14;
  }
  int e = cx_grupos_do_sorteio(&g_cx_res, sorteio, gr, &um_por_pote);
  if (e) { logf("fl26brasil: Club World Cup -- the draw %s: left as drawn (ML-CWC)", e == -1 ? "holds a club not of the field" : "is not 8 clubs a pot"); return; }
  int mov = cx_reparar(&g_cx_res, gr);
  if (mov < 0 && !um_por_pote) { logf("fl26brasil: Club World Cup -- no arrangement keeps the confederations apart: left as drawn (ML-CWC)"); return; }
  if (mov > 0 || (mov == 0 && !um_por_pote))
    for (int g = 0; g < CX_GRUPOS; g++) {
      uint32_t* cl = rec_clubs(get_rec(cwc_rep(g)));
      for (int p = 0; p < 4; p++) cl[p] = g_cx_h[gr[g][p]];
    }
  char line[256]; int o = 0;
  for (int g = 0; g < CX_GRUPOS; g++)
    o += snprintf(line + o, sizeof line - o, " %c:%u/%u/%u/%u", 'A' + g, g_cx_res.s[gr[g][0]].tid, g_cx_res.s[gr[g][1]].tid,
                  g_cx_res.s[gr[g][2]].tid, g_cx_res.s[gr[g][3]].tid);
  logf("fl26brasil: Club World Cup %d groups -- %s, %s, %d club(s) moved inside their pot;%s (ML-CWC)", g_cx_res.C,
       um_por_pote ? "drawn one club a pot" : "the draw mixed the pots, rebuilt by pot in its order",
       mov < 0 ? "no arrangement keeps the confederations apart (left as drawn)" : "confederations apart", mov < 0 ? 0 : mov, line);
}
