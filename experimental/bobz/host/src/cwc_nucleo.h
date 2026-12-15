#ifndef CWC_NUCLEO_H
#define CWC_NUCLEO_H
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

#ifndef CX_LOG
#define CX_LOG(...) ((void)0)
#endif

#define CX_NCONF   8
#define CX_MAXCOMP 8
#define CX_MAXJ    16384
#define CX_MAXH    1024
#define CX_MAXCL   1024
#define CX_N       32
#define CX_GRUPOS  8
#define CX_MAXSEDE 32
#define CX_MAXOV   64
#define CX_MAXPEND 64
#define CX_MAXREJ  128
static const char* const CX_CONF[CX_NCONF] = { "?", "?", "UEFA", "AFC", "CONMEBOL", "CAF", "CONCACAF", "OFC" };
enum { CX_M_CAMPEAO = 1, CX_M_RANKING, CX_M_OFC, CX_M_SEDE, CX_M_RESERVA };
static const char* const CX_METODO[6] = { "?", "campeao", "ranking", "ofc", "sede", "reserva" };

typedef struct { uint16_t comp; uint8_t confed, virada, compat; } cx_comp_t;
typedef struct { int8_t v, e, d, fase, entrada; } cx_pts_t;

typedef struct { uint32_t when, a, b; uint16_t reg; uint8_t g[6]; uint8_t comp, tipo; } cx_jogo_t;
typedef struct { uint32_t tid; uint16_t E, comp; uint8_t confed, camp, v, e, d, fases; uint16_t gp, gc; } cx_hist_t;
typedef struct { uint16_t comp, E; int n; } cx_pend_t;

typedef struct {
  int on;
  cx_comp_t comp[CX_MAXCOMP]; int ncomp;
  uint8_t vagas[CX_NCONF], vaga_sede;
  cx_pts_t pts[CX_NCONF];
  uint8_t limite, ofc_ranking;
  uint16_t sede_ano[CX_MAXSEDE], sede_pais[CX_MAXSEDE]; int nsede;
  uint32_t ov_tid[CX_MAXOV]; uint16_t ov_pais[CX_MAXOV]; int nov;
  cx_hist_t h[CX_MAXH]; int nh;
  uint8_t confed_pais[512]; int nconfed;
} cx_cfg_t;
static cx_cfg_t g_cx;
static uint8_t g_cx_reg[65536];

static int cx_conf_cod(const char* s)
{
  for (int i = 2; i < CX_NCONF; i++) if (!strcmp(s, CX_CONF[i])) return i;
  int v = atoi(s);
  return v >= 2 && v < CX_NCONF ? v : 0;
}
static const char* cx_campo(const char* l, const char* k)
{
  size_t n = strlen(k);
  for (const char* p = l; (p = strstr(p, k)); p++)
    if ((p == l || p[-1] == ' ') && p[n] == '=') return p + n + 1;
  return 0;
}
static int cx_int(const char* l, const char* k, int dflt) { const char* p = cx_campo(l, k); return p ? atoi(p) : dflt; }
static int cx_comp_idx(uint16_t comp)
{
  for (int i = 0; i < g_cx.ncomp; i++) if (g_cx.comp[i].comp == comp) return i;
  return -1;
}

static int cx_linha(char* l)
{
  char* nota = strchr(l, '#');
  if (nota) *nota = 0;
  size_t n = strlen(l);
  while (n && (l[n - 1] == '\n' || l[n - 1] == '\r' || l[n - 1] == ' ')) l[--n] = 0;
  if (!n || l[0] == '#') return 0;
  char cmd[16] = { 0 };
  sscanf(l, "%15s", cmd);
  if (!strcmp(cmd, "comp")) {
    int c = 0; sscanf(l + 5, "%d", &c);
    int cf = cx_int(l, "confed", 0), vir = cx_int(l, "virada", 0);
    if (c <= 0 || c > 65535 || cf < 2 || cf >= CX_NCONF || vir < 1 || vir > 13 || g_cx.ncomp >= CX_MAXCOMP || cx_comp_idx((uint16_t)c) >= 0) return 1;
    g_cx.comp[g_cx.ncomp++] = (cx_comp_t){ (uint16_t)c, (uint8_t)cf, (uint8_t)vir, (uint8_t)cx_int(l, "compat", 0) };
    return 0;
  }
  if (!strcmp(cmd, "regs")) {
    int c = 0, used = 0; if (sscanf(l + 5, "%d %n", &c, &used) < 1) return 2;
    int ci = cx_comp_idx((uint16_t)c);
    if (ci < 0) return 2;
    for (char* p = l + 5 + used; *p; ) {
      long r = strtol(p, &p, 10); if (*p != ':') return 2;
      long t = strtol(p + 1, &p, 10);
      if (r <= 0 || r > 65535 || (t != 2 && t != 3)) return 2;
      g_cx_reg[r] = (uint8_t)((ci + 1) | t << 4);
      while (*p == ',' || *p == ' ') p++;
    }
    return 0;
  }
  if (!strcmp(cmd, "vagas")) {
    int tot = 0;
    for (int i = 2; i < CX_NCONF; i++) { g_cx.vagas[i] = (uint8_t)cx_int(l, CX_CONF[i], 0); tot += g_cx.vagas[i]; }
    g_cx.vaga_sede = (uint8_t)cx_int(l, "sede", 0);
    return tot + g_cx.vaga_sede == CX_N ? 0 : 3;
  }
  if (!strcmp(cmd, "pontos")) {
    char k[16] = { 0 }; sscanf(l + 7, "%15s", k);
    int cf = cx_conf_cod(k);
    if (!cf) return 4;
    g_cx.pts[cf] = (cx_pts_t){ (int8_t)cx_int(l, "v", 3), (int8_t)cx_int(l, "e", 1), (int8_t)cx_int(l, "d", 0),
                              (int8_t)cx_int(l, "fase", 3), (int8_t)cx_int(l, "entrada", 0) };
    return 0;
  }
  if (!strcmp(cmd, "limite")) { g_cx.limite = (uint8_t)atoi(l + 7); return g_cx.limite ? 0 : 5; }
  if (!strcmp(cmd, "ofc")) { g_cx.ofc_ranking = strstr(l + 4, "ranking") != 0; return 0; }
  if (!strcmp(cmd, "sede")) {
    int a = 0, p = 0, n = sscanf(l + 5, "%d %d", &a, &p);
    if (n == 1) { p = a; a = 0; }
    if (n < 1 || g_cx.nsede >= CX_MAXSEDE || p < 0 || p >= 512) return 6;
    g_cx.sede_ano[g_cx.nsede] = (uint16_t)a; g_cx.sede_pais[g_cx.nsede++] = (uint16_t)p;
    return 0;
  }
  if (!strcmp(cmd, "assoc")) {
    unsigned t = 0; int p = 0;
    if (sscanf(l + 6, "%u %d", &t, &p) != 2 || g_cx.nov >= CX_MAXOV || p <= 0 || p >= 512) return 7;
    g_cx.ov_tid[g_cx.nov] = t; g_cx.ov_pais[g_cx.nov++] = (uint16_t)p;
    return 0;
  }
  if (!strcmp(cmd, "hist")) {
    char k[16] = { 0 }; int E = 0; unsigned t = 0;
    if (sscanf(l + 5, "%15s %d %u", k, &E, &t) != 3 || g_cx.nh >= CX_MAXH) return 8;
    int cf = cx_conf_cod(k);
    if (!cf || E < 1990 || E > 2200 || !t) return 8;
    g_cx.h[g_cx.nh++] = (cx_hist_t){ t, (uint16_t)E, (uint16_t)cx_int(l, "comp", 0), (uint8_t)cf, (uint8_t)(strstr(l, " campeao") != 0),
                                     (uint8_t)cx_int(l, "v", 0), (uint8_t)cx_int(l, "e", 0), (uint8_t)cx_int(l, "d", 0),
                                     (uint8_t)cx_int(l, "fases", 0), (uint16_t)cx_int(l, "gp", 0), (uint16_t)cx_int(l, "gc", 0) };
    return 0;
  }
  if (!strcmp(cmd, "confed")) {
    for (char* p = l + 7; *p; ) {
      long f = strtol(p, &p, 10); if (*p != ':') break;
      long c = strtol(p + 1, &p, 10);
      if (f > 0 && f < 512 && c >= 2 && c < CX_NCONF) { g_cx.confed_pais[f] = (uint8_t)c; g_cx.nconfed++; }
      while (*p == ',') p++;
    }
    return 0;
  }
  return 0;
}

static int cx_validar(void)
{
  if (!g_cx.ncomp || !g_cx.limite || !g_cx.nconfed) return 0;
  int tot = g_cx.vaga_sede;
  for (int i = 2; i < CX_NCONF; i++) tot += g_cx.vagas[i];
  if (tot != CX_N) return 0;
  for (int i = 0; i < g_cx.ncomp; i++) {
    int regs = 0;
    for (int r = 1; r < 65536; r++) if ((g_cx_reg[r] & 15) == i + 1) regs++;
    if (!regs || !g_cx.pts[g_cx.comp[i].confed].v) return 0;
  }
  return 1;
}

static int cx_y(uint32_t w) { return (int)(w >> 9); }
static int cx_mes(uint32_t w) { return (int)(w >> 5 & 15); }
static int cx_E(int ci, uint32_t w) { return cx_y(w) + (cx_mes(w) >= g_cx.comp[ci].virada); }

static const char* cx_rotulo(int ci, int E, char* b, size_t n)
{
  if (ci >= 0 && g_cx.comp[ci].virada <= 12) snprintf(b, n, "%d/%02d", E - 1, E % 100);
  else snprintf(b, n, "%d", E);
  return b;
}
static int cx_dias(uint32_t w) { return cx_y(w) * 372 + cx_mes(w) * 31 + (int)(w & 31); }

typedef struct { uint32_t tid; uint16_t E, comp; uint8_t confed, camp, sim, v, e, d, fases; int16_t pts; uint16_t gp, gc; } cx_ed_t;

static int cx_edicao(const cx_jogo_t* js, int nj, int ci, int E, int pend, cx_ed_t* out, int cap, uint32_t* campeao)
{
  typedef struct { uint16_t reg; uint32_t lo, hi; int last; int ga, gb, pa, pb; } tie_t;
  static tie_t tie[512];
  int nt = 0, n = 0;
  *campeao = 0;
  for (int i = 0; i < nj; i++) {
    const cx_jogo_t* j = &js[i];
    if (j->comp != ci || cx_E(ci, j->when) != E || !j->a || !j->b || j->a == j->b) continue;
    int at[2] = { -1, -1 }; uint32_t side[2] = { j->a, j->b };
    for (int s = 0; s < 2; s++) {
      for (int k = 0; k < n; k++) if (out[k].tid == side[s]) at[s] = k;
      if (at[s] < 0 && n < cap) {
        memset(&out[n], 0, sizeof out[n]);
        out[n].tid = side[s]; out[n].E = (uint16_t)E; out[n].comp = g_cx.comp[ci].comp; out[n].confed = g_cx.comp[ci].confed; out[n].sim = 1;
        at[s] = n++;
      }
    }
    if (at[0] < 0 || at[1] < 0) continue;
    int ga = j->g[0] + j->g[1], gb = j->g[3] + j->g[4];
    cx_ed_t* A = &out[at[0]]; cx_ed_t* B = &out[at[1]];
    A->gp += ga; A->gc += gb; B->gp += gb; B->gc += ga;
    if (ga > gb) { A->v++; B->d++; } else if (ga < gb) { A->d++; B->v++; } else { A->e++; B->e++; }
    if (j->tipo == 2) { A->fases |= 0x80; B->fases |= 0x80; continue; }
    uint32_t lo = j->a < j->b ? j->a : j->b, hi = j->a ^ j->b ^ lo;
    int k = 0;
    while (k < nt && !(tie[k].reg == j->reg && tie[k].lo == lo && tie[k].hi == hi)) k++;
    if (k == nt) {
      if (nt >= 512) continue;
      memset(&tie[nt], 0, sizeof tie[nt]); tie[nt].reg = j->reg; tie[nt].lo = lo; tie[nt].hi = hi; tie[nt].last = -1; nt++;
      A->fases++; B->fases++;
    }
    int alo = j->a == lo;
    tie[k].ga += alo ? ga : gb; tie[k].gb += alo ? gb : ga;
    int d = cx_dias(j->when);
    if (d >= tie[k].last) { tie[k].last = d; tie[k].pa = alo ? j->g[2] : j->g[5]; tie[k].pb = alo ? j->g[5] : j->g[2]; }
  }

  int f = -1;
  for (int k = 0; k < nt; k++) if (f < 0 || tie[k].last > tie[f].last) f = k;
  if (f >= 0 && pend <= 0) {
    int sozinho = 1;
    for (int k = 0; k < nt; k++) if (k != f && tie[f].last - tie[k].last < 10) sozinho = 0;
    int w = tie[f].ga != tie[f].gb ? (tie[f].ga > tie[f].gb ? 1 : 2) : tie[f].pa != tie[f].pb ? (tie[f].pa > tie[f].pb ? 1 : 2) : 0;
    if (sozinho && w) *campeao = w == 1 ? tie[f].lo : tie[f].hi;
  }
  const cx_pts_t* P = &g_cx.pts[g_cx.comp[ci].confed];
  for (int k = 0; k < n; k++) {
    cx_ed_t* x = &out[k];
    int fases = (x->fases & 0x7f) + (x->fases >> 7);
    x->fases = (uint8_t)fases;
    x->camp = x->tid == *campeao;
    x->pts = (int16_t)(P->v * x->v + P->e * x->e + P->d * x->d + (fases ? P->entrada + P->fase * (fases - 1) : 0));
  }
  return n;
}
static int16_t cx_pts_hist(const cx_hist_t* h)
{
  const cx_pts_t* P = &g_cx.pts[h->confed];
  return (int16_t)(P->v * h->v + P->e * h->e + P->d * h->d + (h->fases ? P->entrada + P->fase * (h->fases - 1) : 0));
}

static cx_jogo_t g_cx_j[CX_MAXJ]; static int g_cx_nj;
static uint16_t g_cx_hash[32768];
static uint8_t g_cx_visto[CX_MAXJ];
static cx_pend_t g_cx_pend[CX_MAXPEND]; static int g_cx_npend;
static uint32_t cx_hk(const cx_jogo_t* j) { uint32_t h = j->when * 2654435761u ^ j->a * 40503u ^ j->b * 2246822519u ^ j->reg; return (h ^ h >> 15) & 32767; }
static int cx_mesmo(const cx_jogo_t* x, const cx_jogo_t* y) { return x->when == y->when && x->a == y->a && x->b == y->b && x->reg == y->reg; }
static void cx_ledger_limpar(void) { g_cx_nj = 0; memset(g_cx_hash, 0, sizeof g_cx_hash); g_cx_npend = 0; }

static int cx_por(const cx_jogo_t* j)
{
  uint32_t h = cx_hk(j);
  for (int s = 0; s < 32768; s++, h = (h + 1) & 32767) {
    if (!g_cx_hash[h]) {
      if (g_cx_nj >= CX_MAXJ) return -1;
      g_cx_visto[g_cx_nj] = 1;
      g_cx_j[g_cx_nj] = *j; g_cx_hash[h] = (uint16_t)(++g_cx_nj);
      return 1;
    }
    int i = g_cx_hash[h] - 1;
    cx_jogo_t* x = &g_cx_j[i];
    if (cx_mesmo(x, j)) {
      g_cx_visto[i] = 1;
      if (!memcmp(x->g, j->g, 6) && x->comp == j->comp && x->tipo == j->tipo) return 0;
      *x = *j; return 2;
    }
  }
  return -1;
}
static void cx_pend_add(uint16_t comp, uint16_t E)
{
  for (int i = 0; i < g_cx_npend; i++) if (g_cx_pend[i].comp == comp && g_cx_pend[i].E == E) { g_cx_pend[i].n++; return; }
  if (g_cx_npend < CX_MAXPEND) g_cx_pend[g_cx_npend++] = (cx_pend_t){ comp, E, 1 };
}
static int cx_pend(uint16_t comp, uint16_t E)
{
  for (int i = 0; i < g_cx_npend; i++) if (g_cx_pend[i].comp == comp && g_cx_pend[i].E == E) return g_cx_pend[i].n;
  return 0;
}

static int cx_marca(const cx_jogo_t* j) { return j->reg == 0; }
static int cx_E_de(const cx_jogo_t* j) { uint8_t x = g_cx_reg[j->reg]; return x ? cx_E((x & 15) - 1, j->when) : -1; }

static int cx_podar_um(uint16_t reg, int E)
{
  static cx_jogo_t t[CX_MAXJ]; int n = 0, fora = 0;
  for (int i = 0; i < g_cx_nj; i++) {
    if (g_cx_j[i].reg == reg && cx_E_de(&g_cx_j[i]) == E && !g_cx_visto[i]) { fora++; continue; }
    t[n] = g_cx_j[i]; g_cx_visto[n] = g_cx_visto[i]; n++;
  }
  if (!fora) return 0;
  g_cx_nj = 0; memset(g_cx_hash, 0, sizeof g_cx_hash);
  static uint8_t v[CX_MAXJ]; memcpy(v, g_cx_visto, (size_t)n);
  for (int i = 0; i < n; i++) cx_por(&t[i]);
  memcpy(g_cx_visto, v, (size_t)n);
  return fora;
}

static int cx_varredura(const cx_jogo_t* tab, const uint8_t* jogada, int n, cx_jogo_t* out, int cap, int st[3])
{
  typedef struct { uint16_t reg, E; } re_t;
  static re_t vis[512]; static uint8_t podado[512];
  static int16_t ond[CX_MAXJ];
  static int8_t rr[CX_MAXJ];
  static uint8_t novo[CX_MAXJ];
  int nv = 0, no = 0;
  if (n > CX_MAXJ) n = CX_MAXJ;
  memset(st, 0, 3 * sizeof *st);
  g_cx_npend = 0;
  memset(g_cx_visto, 0, sizeof g_cx_visto);
  for (int i = 0; i < n; i++) {
    const cx_jogo_t* j = &tab[i];
    int E = cx_E(j->comp, j->when), k = 0;
    while (k < nv && !(vis[k].reg == j->reg && vis[k].E == E)) k++;
    if (k == nv && nv < 512) { vis[nv].reg = j->reg; vis[nv].E = (uint16_t)E; nv++; }
    ond[i] = (int16_t)(k < nv ? k : -1); rr[i] = 0;
    if (!jogada[i]) { cx_pend_add(g_cx.comp[j->comp].comp, (uint16_t)E); continue; }
    rr[i] = (int8_t)cx_por(j);
    if (rr[i] > 0) st[rr[i] - 1]++;
  }
  for (int k = 0; k < nv; k++) { int f = cx_podar_um(vis[k].reg, vis[k].E); podado[k] = f > 0; st[2] += f; }
  memset(novo, 0, sizeof novo);
  for (int i = 0; i < n; i++) {
    if (!jogada[i] || !(rr[i] > 0 || (ond[i] >= 0 && podado[ond[i]]))) continue;
    uint32_t h = cx_hk(&tab[i]);
    while (g_cx_hash[h] && !cx_mesmo(&g_cx_j[g_cx_hash[h] - 1], &tab[i])) h = (h + 1) & 32767;
    if (g_cx_hash[h]) novo[g_cx_hash[h] - 1] = 1;
  }
  for (int k = 0; k < nv; k++) {
    if (!podado[k]) continue;
    if (no >= cap) return -1;
    memset(&out[no], 0, sizeof out[no]); out[no].a = vis[k].reg; out[no].b = vis[k].E; no++;
  }
  for (int i = 0; i < g_cx_nj; i++) {
    if (!novo[i]) continue;
    if (no >= cap) return -1;
    out[no++] = g_cx_j[i];
  }
  return no;
}

#define CX_MAGIC "FL27CWC1"
typedef struct { uint32_t car; int32_t escrito; cx_jogo_t j; uint32_t check; } cx_reg_t;
static uint32_t cx_fnv(const void* p, size_t n)
{
  const unsigned char* b = (const unsigned char*)p; uint32_t h = 2166136261u;
  for (size_t i = 0; i < n; i++) { h ^= b[i]; h *= 16777619u; }
  return h;
}

static int cx_ledger_ler(FILE* f, uint32_t car, int hoje)
{
  cx_ledger_limpar();
  if (!f) return -1;
  char m[8];
  if (fread(m, 8, 1, f) != 1 || memcmp(m, CX_MAGIC, 8)) return 0;
  static cx_jogo_t t[2 * CX_MAXJ]; int n = 0;
  cx_reg_t r;
  while (fread(&r, sizeof r, 1, f) == 1) {
    if (r.check != cx_fnv(&r, sizeof r - 4) || r.car != car || r.escrito > hoje) continue;
    if (cx_marca(&r.j)) {
      uint16_t reg = (uint16_t)r.j.a; int E = (int)r.j.b, k = 0;
      for (int i = 0; i < n; i++) if (!(t[i].reg == reg && cx_E_de(&t[i]) == E)) t[k++] = t[i];
      n = k;
      continue;
    }
    uint8_t x = g_cx_reg[r.j.reg];
    if (!x) continue;
    r.j.comp = (uint8_t)((x & 15) - 1); r.j.tipo = (uint8_t)(x >> 4);
    if (n < 2 * CX_MAXJ) t[n++] = r.j;
  }
  for (int i = 0; i < n; i++) cx_por(&t[i]);
  return g_cx_nj;
}
static int cx_ledger_escrever(FILE* f, uint32_t car, int hoje, const cx_jogo_t* js, int n)
{
  if (!f) return 0;
  fseek(f, 0, SEEK_END);
  if (ftell(f) < 8 && fwrite(CX_MAGIC, 8, 1, f) != 1) return 0;
  int ok = 0;
  for (int i = 0; i < n; i++) {
    cx_reg_t r; memset(&r, 0, sizeof r);
    r.car = car; r.escrito = hoje; r.j = js[i]; r.check = cx_fnv(&r, sizeof r - 4);
    ok += fwrite(&r, sizeof r, 1, f) == 1;
  }
  return ok;
}

typedef struct {
  uint32_t tid; uint8_t confed; int16_t pais;
  int tot, best, gd, gf; int16_t porE[4];
  uint16_t best_E, best_comp;
} cx_rk_t;
typedef struct {
  uint32_t tid; uint8_t confed, pote, metodo, idx; int16_t pais; uint16_t E, comp; int pts, best, gd, gf;
} cx_sel_t;
typedef struct { uint32_t tid; uint8_t confed; char motivo[48]; } cx_rej_t;
typedef struct {
  int C; cx_sel_t s[CX_N]; int n;
  cx_rej_t rej[CX_MAXREJ]; int nrej;
  int nhist_usado, nhist_ignorado, nsim;
} cx_res_t;
typedef int (*cx_pais_fn)(uint32_t tid);

static int cx_cmp_rk(const cx_rk_t* x, const cx_rk_t* y)
{
  if (x->tot != y->tot) return y->tot - x->tot;
  if (x->best != y->best) return y->best - x->best;
  for (int k = 0; k < 4; k++) if (x->porE[k] != y->porE[k]) return y->porE[k] - x->porE[k];
  if (x->gd != y->gd) return y->gd - x->gd;
  if (x->gf != y->gf) return y->gf - x->gf;
  return x->tid < y->tid ? -1 : x->tid > y->tid;
}
static void cx_ordenar(cx_rk_t* r, int n)
{
  for (int a = 1; a < n; a++)
    for (int b = a; b > 0 && cx_cmp_rk(&r[b], &r[b - 1]) < 0; b--) { cx_rk_t t = r[b]; r[b] = r[b - 1]; r[b - 1] = t; }
}
static int cx_pais_de(uint32_t tid, cx_pais_fn pais)
{
  for (int i = 0; i < g_cx.nov; i++) if (g_cx.ov_tid[i] == tid) return pais(tid) < 0 ? -1 : g_cx.ov_pais[i];
  return pais(tid);
}
static void cx_rejeitar(cx_res_t* R, uint32_t tid, uint8_t cf, const char* m)
{
  for (int i = 0; i < R->nrej; i++) if (R->rej[i].tid == tid && !strcmp(R->rej[i].motivo, m)) return;
  if (R->nrej < CX_MAXREJ) { R->rej[R->nrej].tid = tid; R->rej[R->nrej].confed = cf; snprintf(R->rej[R->nrej].motivo, 48, "%s", m); R->nrej++; }
}
static int cx_tem(const cx_res_t* R, uint32_t tid) { for (int i = 0; i < R->n; i++) if (R->s[i].tid == tid) return 1; return 0; }
static int cx_conta_pais(const cx_res_t* R, int pais) { int n = 0; for (int i = 0; i < R->n; i++) n += R->s[i].pais == pais && R->s[i].metodo != CX_M_SEDE; return n; }

static int cx_elegivel(cx_res_t* R, uint32_t tid, uint8_t cf, cx_pais_fn pais, int* p_out)
{
  int p = cx_pais_de(tid, pais);
  *p_out = p;
  if (p < 0) { cx_rejeitar(R, tid, cf, "ausente da DB"); return 0; }
  if (g_cx.confed_pais[p] != cf) {
    char m[48]; snprintf(m, sizeof m, "associacao %d e da %s, nao da %s", p, CX_CONF[g_cx.confed_pais[p] & 7], CX_CONF[cf]);
    cx_rejeitar(R, tid, cf, m); return 0;
  }
  return 1;
}
static void cx_put(cx_res_t* R, const cx_rk_t* k, int pais, uint8_t metodo, uint16_t E, uint16_t comp)
{
  cx_sel_t* s = &R->s[R->n++];
  memset(s, 0, sizeof *s);
  s->tid = k->tid; s->confed = k->confed; s->pais = (int16_t)pais; s->metodo = metodo; s->E = E; s->comp = comp;
  s->pts = k->tot; s->best = k->best; s->gd = k->gd; s->gf = k->gf;
}

static cx_ed_t g_cx_ed[4096]; static int g_cx_ned;
static cx_rk_t g_cx_rk[CX_MAXCL]; static int g_cx_nrk;

static void cx_montar_edicoes(cx_res_t* R, int C, uint32_t camp[][4][2], int ncamp[CX_NCONF])
{
  g_cx_ned = 0;
  memset(ncamp, 0, sizeof(int) * CX_NCONF);
  uint8_t simulado[CX_NCONF][4]; memset(simulado, 0, sizeof simulado);
  for (int ci = 0; ci < g_cx.ncomp; ci++)
    for (int E = C - 4; E <= C - 1; E++) {
      uint32_t ch = 0;
      int n = cx_edicao(g_cx_j, g_cx_nj, ci, E, cx_pend(g_cx.comp[ci].comp, (uint16_t)E), g_cx_ed + g_cx_ned,
                        (int)(sizeof g_cx_ed / sizeof *g_cx_ed) - g_cx_ned, &ch);
      if (!n) continue;
      uint8_t cf = g_cx.comp[ci].confed;
      simulado[cf][E - (C - 4)] = 1;
      g_cx_ned += n; R->nsim++;
      if (ch) { camp[cf][E - (C - 4)][0] = ch; camp[cf][E - (C - 4)][1] = g_cx.comp[ci].comp; }
    }
  for (int i = 0; i < g_cx.nh; i++) {
    const cx_hist_t* h = &g_cx.h[i];
    if (h->E < C - 4 || h->E > C - 1) continue;
    if (simulado[h->confed][h->E - (C - 4)]) { R->nhist_ignorado++; continue; }
    if (g_cx_ned >= (int)(sizeof g_cx_ed / sizeof *g_cx_ed)) break;
    cx_ed_t* x = &g_cx_ed[g_cx_ned++];
    memset(x, 0, sizeof *x);
    x->tid = h->tid; x->E = h->E; x->comp = h->comp; x->confed = h->confed; x->camp = h->camp; x->v = h->v; x->e = h->e; x->d = h->d;
    x->fases = h->fases; x->gp = h->gp; x->gc = h->gc; x->pts = cx_pts_hist(h);
    if (h->camp) { camp[h->confed][h->E - (C - 4)][0] = h->tid; camp[h->confed][h->E - (C - 4)][1] = h->comp; }
    R->nhist_usado++;
  }
}
static void cx_ranking(uint8_t cf, int C)
{
  g_cx_nrk = 0;
  for (int i = 0; i < g_cx_ned; i++) {
    const cx_ed_t* x = &g_cx_ed[i];
    if (cf && x->confed != cf) continue;
    int k = 0;
    while (k < g_cx_nrk && g_cx_rk[k].tid != x->tid) k++;
    if (k == g_cx_nrk) {
      if (g_cx_nrk >= CX_MAXCL) continue;
      memset(&g_cx_rk[k], 0, sizeof g_cx_rk[k]); g_cx_rk[k].tid = x->tid; g_cx_rk[k].confed = x->confed; g_cx_rk[k].best = -32768; g_cx_nrk++;
    }
    cx_rk_t* r = &g_cx_rk[k];
    r->tot += x->pts; r->gd += x->gp - x->gc; r->gf += x->gp;
    r->porE[C - 1 - x->E] += x->pts;
    if (x->pts > r->best) { r->best = x->pts; r->best_E = x->E; r->best_comp = x->comp; }
  }
  cx_ordenar(g_cx_rk, g_cx_nrk);
}
static const cx_rk_t* cx_rk_de(uint32_t tid)
{
  for (int i = 0; i < g_cx_nrk; i++) if (g_cx_rk[i].tid == tid) return &g_cx_rk[i];
  return 0;
}

static int cx_vagas(cx_res_t* R, uint8_t cf, int C, uint32_t camp[][4][2], cx_pais_fn pais)
{
  int quer = g_cx.vagas[cf], tinha = R->n;
  if (!quer) return 0;
  cx_ranking(cf, C);
  int npc = 0; int pc[8]; int cpc[8];
  if (cf != 7 || !g_cx.ofc_ranking) {

    for (int k = 0; k < 4 && R->n - tinha < quer; k++) {
      int e = cf == 7 ? 3 - k : k;
      uint32_t t = camp[cf][e][0];
      if (!t) continue;
      if (cx_tem(R, t)) { if (cf != 7) cx_rejeitar(R, t, cf, "campeao repetido: a vaga vai ao ranking"); continue; }
      int p;
      if (!cx_elegivel(R, t, cf, pais, &p)) continue;
      const cx_rk_t* rk = cx_rk_de(t);
      cx_rk_t z; memset(&z, 0, sizeof z); z.tid = t; z.confed = cf;
      cx_put(R, rk ? rk : &z, p, cf == 7 ? CX_M_OFC : CX_M_CAMPEAO, (uint16_t)(C - 4 + e), (uint16_t)camp[cf][e][1]);
      int j = 0; while (j < npc && pc[j] != p) j++;
      if (j == npc && npc < 8) { pc[npc] = p; cpc[npc++] = 0; }
      if (j < 8) cpc[j]++;
      if (cf == 7) break;
    }
  }
  for (int i = 0; i < g_cx_nrk && R->n - tinha < quer; i++) {
    const cx_rk_t* k = &g_cx_rk[i];
    if (cx_tem(R, k->tid)) continue;
    int p;
    if (!cx_elegivel(R, k->tid, cf, pais, &p)) continue;
    int fechado = 0;
    for (int j = 0; j < npc; j++) if (pc[j] == p && cpc[j] > g_cx.limite) fechado = 1;
    if (fechado || cx_conta_pais(R, p) >= g_cx.limite) {
      char m[48]; snprintf(m, sizeof m, "limite de %u por associacao (%d)", (unsigned)g_cx.limite, p);
      cx_rejeitar(R, k->tid, cf, m); continue;
    }
    cx_put(R, k, p, cf == 7 ? CX_M_OFC : CX_M_RANKING, k->best_E, k->best_comp);
  }
  return R->n - tinha;
}
static int cx_sede_pais(int C)
{
  for (int i = 0; i < g_cx.nsede; i++) if (g_cx.sede_ano[i] == C) return g_cx.sede_pais[i];
  for (int i = 0; i < g_cx.nsede; i++) if (!g_cx.sede_ano[i]) return g_cx.sede_pais[i];
  return 0;
}

static int cx_sede(cx_res_t* R, int C, cx_pais_fn pais)
{
  if (!g_cx.vaga_sede) return 0;
  int hp = cx_sede_pais(C);
  uint8_t cf = hp ? g_cx.confed_pais[hp] : 0;
  if (cf) {
    cx_ranking(cf, C);
    for (int i = 0; i < g_cx_nrk; i++) {
      const cx_rk_t* k = &g_cx_rk[i];
      if (!cx_tem(R, k->tid) && cx_pais_de(k->tid, pais) == hp) { cx_put(R, k, hp, CX_M_SEDE, k->best_E, k->best_comp); return 1; }
    }
  }
  char m[48]; snprintf(m, sizeof m, "sede %d sem clube no ranking: ranking geral", hp);
  cx_rejeitar(R, 0, cf, m);
  cx_ranking(0, C);
  for (int i = 0; i < g_cx_nrk; i++) {
    const cx_rk_t* k = &g_cx_rk[i];
    int p;
    if (cx_tem(R, k->tid) || !cx_elegivel(R, k->tid, k->confed, pais, &p) || cx_conta_pais(R, p) >= g_cx.limite) continue;
    cx_put(R, k, p, CX_M_SEDE, k->best_E, k->best_comp);
    return 1;
  }
  return 0;
}

static void cx_reserva(cx_res_t* R, int C, cx_pais_fn pais)
{
  static const uint8_t ORD[6] = { 2, 4, 3, 5, 6, 7 };
  for (int o = 0; o < 6 && R->n < CX_N; o++) {
    uint8_t cf = ORD[o];
    cx_ranking(cf, C);
    for (int i = 0; i < g_cx_nrk && R->n < CX_N; i++) {
      const cx_rk_t* k = &g_cx_rk[i];
      int p;
      if (cx_tem(R, k->tid) || !cx_elegivel(R, k->tid, cf, pais, &p) || cx_conta_pais(R, p) >= g_cx.limite) continue;
      cx_put(R, k, p, CX_M_RESERVA, k->best_E, k->best_comp);
    }
  }
}

static int cx_cmp_sel(const cx_sel_t* x, const cx_sel_t* y)
{
  if (x->pts != y->pts) return y->pts - x->pts;
  if (x->best != y->best) return y->best - x->best;
  if (x->gd != y->gd) return y->gd - x->gd;
  return x->tid < y->tid ? -1 : x->tid > y->tid;
}
static void cx_potes(cx_res_t* R)
{
  cx_sel_t* s = R->s; int n = R->n;
  for (int a = 1; a < n; a++)
    for (int b = a; b > 0 && cx_cmp_sel(&s[b], &s[b - 1]) < 0; b--) { cx_sel_t t = s[b]; s[b] = s[b - 1]; s[b - 1] = t; }
  int rk[CX_N], cnt[CX_NCONF] = { 0 };
  for (int i = 0; i < n; i++) rk[i] = s[i].metodo == CX_M_SEDE ? 99 : cnt[s[i].confed & 7]++;
  int ordem[CX_N], no = 0, usado[CX_N] = { 0 };
  for (int fase = 0; fase < 4; fase++)
    for (int i = 0; i < n; i++) {
      if (usado[i]) continue;
      int cf = s[i].confed, r = rk[i], ok;
      if (s[i].metodo == CX_M_SEDE) ok = fase == 3;
      else if (fase == 0) ok = (cf == 2 || cf == 4) && r < 4;
      else if (fase == 1) ok = cf == 2;
      else if (fase == 2) ok = cf == 4 || ((cf == 3 || cf == 5 || cf == 6) && r < 2);
      else ok = 1;
      if (ok) { ordem[no++] = i; usado[i] = 1; }
    }
  cx_sel_t t[CX_N];
  for (int i = 0; i < n; i++) { t[i] = s[ordem[i]]; t[i].pote = (uint8_t)(i / 8 + 1); t[i].idx = (uint8_t)i; }
  memcpy(s, t, sizeof(cx_sel_t) * (size_t)n);
}

static int cx_classificar(cx_res_t* R, int C, cx_pais_fn pais)
{
  memset(R, 0, sizeof *R);
  R->C = C;
  uint32_t camp[CX_NCONF][4][2]; memset(camp, 0, sizeof camp);
  int ncamp[CX_NCONF];
  cx_montar_edicoes(R, C, camp, ncamp);
  static const uint8_t ORD[6] = { 2, 4, 3, 5, 6, 7 };
  for (int o = 0; o < 6; o++) cx_vagas(R, ORD[o], C, camp, pais);
  cx_sede(R, C, pais);
  if (R->n < CX_N) cx_reserva(R, C, pais);
  if (R->n != CX_N) return 0;
  for (int i = 0; i < CX_N; i++) for (int j = 0; j < i; j++) if (R->s[i].tid == R->s[j].tid) return 0;
  cx_potes(R);
  return 1;
}

static int cx_cabe(const cx_res_t* R, int gr[CX_GRUPOS][4], int g, int pote, int i)
{
  int cf = R->s[i].confed, n = 0;
  for (int p = 0; p < pote; p++) n += R->s[gr[g][p]].confed == cf;
  return n < (cf == 2 ? 2 : 1);
}
static int cx_dfs(const cx_res_t* R, int gr[CX_GRUPOS][4], int pote, const int* clubes, int k, int* livre, int* best, int* cur, int mov, int* bmov)
{
  if (mov >= *bmov) return 0;
  if (k == CX_GRUPOS) { *bmov = mov; memcpy(best, cur, sizeof(int) * CX_GRUPOS); return 1; }
  int i = clubes[k], achou = 0;
  for (int t = 0; t <= CX_GRUPOS; t++) {
    int g = t == 0 ? k : t - 1;
    if (t && g == k) continue;
    if (!livre[g] || !cx_cabe(R, gr, g, pote, i)) continue;
    livre[g] = 0; cur[g] = i;
    achou |= cx_dfs(R, gr, pote, clubes, k + 1, livre, best, cur, mov + (g != k), bmov);
    livre[g] = 1;
  }
  return achou;
}
static int cx_reparar(const cx_res_t* R, int gr[CX_GRUPOS][4])
{
  int total = 0;
  for (int pote = 1; pote < 4; pote++) {
    int clubes[CX_GRUPOS], livre[CX_GRUPOS], best[CX_GRUPOS], cur[CX_GRUPOS], bmov = 99;
    for (int g = 0; g < CX_GRUPOS; g++) { clubes[g] = gr[g][pote]; livre[g] = 1; }
    if (!cx_dfs(R, gr, pote, clubes, 0, livre, best, cur, 0, &bmov)) return -1;
    for (int g = 0; g < CX_GRUPOS; g++) gr[g][pote] = best[g];
    total += bmov;
  }
  return total;
}

static int cx_grupos_do_sorteio(const cx_res_t* R, const uint32_t* sorteio, int gr[CX_GRUPOS][4], int* um_por_pote)
{
  int np[4] = { 0 };
  *um_por_pote = 1;
  for (int k = 0; k < CX_N; k++) {
    int i = 0;
    while (i < R->n && R->s[i].tid != sorteio[k]) i++;
    if (i == R->n) return -1;
    int p = R->s[i].pote - 1;
    if (p < 0 || p > 3 || np[p] >= CX_GRUPOS) return -2;
    if (np[p] != k / 4) *um_por_pote = 0;
    gr[np[p]++][p] = i;
  }
  return 0;
}
#endif
